// RV32I. All code except the interface intrinsics is shared across devices.
typedef unsigned U;
typedef struct {U x,y;} Pair;
typedef struct {
    U fixed, row[32];
    Pair work[128];
    U order[24];
    Pair demos[12];
    U age,m1,m2;
} Input;
#define data ((volatile Input*)0x6800)
#define io ((volatile U*)0x10000)
static U tab[8][16];

#define OP(NAME,K) static inline U NAME(U a,U b){U z; \
    __asm__ volatile(".insn r 0x2b, 0, " #K ", %0, %1, %2":"=r"(z):"r"(a),"r"(b));return z;}
OP(two,0)
OP(put,1)
OP(one,2)

static inline __attribute__((always_inline)) void prepare(U device){
    for(U i=0;i<8;i++){
        U a=data->row[4*i],b=data->row[4*i+1],c=data->row[4*i+2],d=data->row[4*i+3];
        U t[16]={0,a,b,a|b,c,a|c,b|c,a|b|c,d,a|d,b|d,a|b|d,c|d,a|c|d,b|c|d,a|b|c|d};
        #pragma clang loop unroll(full)
        for(U j=0;j<16;j++){
            if(device){if(put(t[j],16*i+j))io[7]=9;}
            else tab[i][j]=t[j];
        }
    }
}
static inline U software(U x){
    U z=0;
    #pragma clang loop unroll(full)
    for(U i=0;i<8;i++){z|=tab[i][x&15];x>>=4;}
    return z;
}

// Reuse an earlier physical device for another one or two generations.
// H_new(x,b) = H_old(H_old(x,m) & b, m), by expansion of the relation.
static U m1,m2;
static inline __attribute__((always_inline)) U older(U x,U gate){
    return two(two(x,m1)&gate,m1);
}
static inline __attribute__((always_inline)) U call(U x,U gate,U age){
    if(age==2)return older(older(x,m2)&gate,m2);
    return age==1?older(x,gate):two(x,gate);
}
static inline __attribute__((always_inline)) U single(U x,U age){
    if(age==2)return older(x,m2);
    return age==1?two(x,m1):one(x,0);
}

// The warm, single-step version reuses the first hop of all twelve inputs.
// The software version has the same optimization.
static inline __attribute__((always_inline)) void solve(U method,U age){
    U first[12];
    if(method){
        for(U i=0;i<12;i++){
            U x=data->demos[i].x;
            first[i]=method==1?software(x):single(x,age);
        }
    }
    U winner=0, found=0;
    for(U j=0;j<24;j++){
        U gate=data->order[j];
        U score=12;
        for(U i=0;i<12;i++){
            U y=method==0 ? call(data->demos[i].x,gate,age) :
                method==1 ? software(first[i]&gate) : single(first[i]&gate,age);
            if(y!=data->demos[i].y){score=i;break;}
        }
        io[4]=gate;
        io[5]=score;
        if(score==12){winner=gate;found=1;break;}
    }
    if(!found){io[7]=4;return;}
    // Produce the actual successor wires. The single-step path gets the
    // existing row for free from the stored graph, no first-hop opcode.
    for(U j=0;j<32;j++){
        U y=method==0?call(1u<<j,winner,age):
            method==1?software(data->row[j]&winner):single(data->row[j]&winner,age);
        io[6]=y;
    }
    io[3]=3;
    io[7]=0;
}

static inline __attribute__((always_inline)) void run(U age){
    if(data->fixed)prepare(1);
    io[3]=1;
    for(U j=0;j<32;j++){
        U y=single(1u<<j,age);
        if(y!=data->row[j]){io[7]=1;return;}
    }
    io[3]=2;
    for(U i=0;i<128;i++)io[2]=call(data->work[i].x,data->work[i].y,age);
    io[1]=1;
    U mode=io[0];
    if(mode==1)prepare(0);
    io[3]=0;
    if(mode==0)solve(0,age);
    else if(mode==1)solve(1,0);
    else solve(2,age);
}
int main(void){
    U age=data->age;
    if(age==0)run(0);
    else {
        m1=data->m1; m2=data->m2;
        if(age==1)run(1); else run(2);
    }
    return 0;
}
