// RV32I. The guest emits feature choices. No host scoring in the loop.
typedef unsigned U;
typedef struct { U lo,hi; } Bits;
typedef struct {
    U writable,steps,service,search;
    Bits mask, center[10];
    U stream[];
} Job;
#define job ((const Job*)0x4800)
#define io ((volatile U*)0x10000)
#define INLINE static inline __attribute__((always_inline))
#define OP(NAME,K) INLINE U NAME(U a, U b) { U z; \
  __asm__ volatile(".insn r 0x2b, 0, " #K ", %0, %1, %2":"=r"(z):"r"(a),"r"(b));return z; }
OP(selected,0)
OP(install,1)
OP(generic,2)
#define B(n) n,n+1,n+1,n+2
#define C(n) B(n),B(n+1),B(n+1),B(n+2)
#define D(n) C(n),C(n+1),C(n+1),C(n+2)
static const unsigned char bits[256]={D(0),D(1),D(1),D(2)};

INLINE U count(U a) {
    return bits[a&255]+bits[(a>>8)&255]+bits[(a>>16)&255]+bits[a>>24];
}
INLINE U distance(U a, U b, Bits mask, U method) {
    if(method==0)return selected(a,b);
    a &= mask.lo; b &= mask.hi;
    if(method==2)return generic(a,b);
    if(method==5)return selected(a,b); // retain a superset of the selected pixels
    return count(a)+count(b);
}
INLINE U infer(U x, U y, Bits mask, U method) {
    U best=~0u;
    for(U c=0;c<10;c++){
        U score=(distance(x^job->center[c].lo,y^job->center[c].hi,mask,method)<<4)|c;
        if(score<best)best=score;
    }
    return best&15;
}

INLINE Bits design(const U *p, Bits mask, U method) {
    U score[8]={0};
    for(U r=0;r<job->search;r++,p+=3){
        U best[8]={~0u,~0u,~0u,~0u,~0u,~0u,~0u,~0u};
        for(U c=0;c<10;c++){
            U a=p[0]^job->center[c].lo,b=p[1]^job->center[c].hi;
            U local[8];
            U total=0;
            // Reuse every byte contribution in method 1. The other
            // methods compute the parent distance just once per class.
            U x=method==1 ? a&mask.lo:a, y=method==1 ? b&mask.hi:b;
            #pragma clang loop unroll(full)
            for(U j=0;j<8;j++){
                local[j]=bits[((j<4?x:y)>>(8*(j&3)))&255];
                if(method==1)total+=local[j];
            }
            if(method!=1)total=distance(a,b,mask,method);
            #pragma clang loop unroll(full)
            for(U j=0;j<8;j++){
                U cost=((total-local[j])<<4)|c;
                if(cost<best[j])best[j]=cost;
            }
        }
        #pragma clang loop unroll(full)
        for(U j=0;j<8;j++)score[j]+=((best[j]&15)==p[2]);
    }
    U chosen=8, winner=0;
    for(U j=0;j<8;j++){
        if(!((j<4?mask.lo:mask.hi)&(255u<<(8*(j&3)))))continue;
        io[4]=(j<<16)|score[j];
        if(chosen==8 || score[j]>winner){winner=score[j];chosen=j;}
    }
    U keep=~(255u<<(8*(chosen&3)));
    if(chosen<4)mask.lo&=keep;else mask.hi&=keep;
    return mask;
}

INLINE void run(U method) {
    const U *p=job->stream;
    Bits mask=job->mask;
    if(method==0 && job->writable && (mask.lo&mask.hi)!=~0u){
        if(install(mask.lo,mask.hi)) { io[7]=1; return; }
    }
    for(U g=0;g<job->steps;g++){
        io[3]=g;
        for(U i=0;i<job->service;i++,p+=2)io[2]=infer(p[0],p[1],mask,method);
        io[8]=g;
        if(!job->search)break;
        mask=design(p,mask,method);
        p+=3*job->search;
        io[5]=mask.lo;
        io[6]=mask.hi;
        if(method==0 && job->writable){
            if(install(mask.lo,mask.hi)){io[7]=2;return;}
            // Read every byte of the changed state before further use.
            for(U j=0;j<8;j++){
                U x=255u<<(8*(j&3));
                U pop=selected(j<4?x:0,j<4?0:x);
                if(pop!=(((j<4?mask.lo:mask.hi)&x)?8u:0u)){io[7]=3;return;}
            }
        }
        io[9]=g;
    }
    io[7]=0;
}
int main(void) {
    io[1]=1;
    switch(io[0]){
        case 0:run(0);break;
        case 1:run(1);break;
        case 2:run(2);break;
        case 3:run(3);break;
        case 5:run(5);break;
        default:io[7]=4;
    }
    return 0;
}
