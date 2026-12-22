// Only this RV32I program selects layers. MODE is read after restore.
// Port 0 serves one resident circuit. The disabled path issues no PCPI.
typedef unsigned U;
typedef struct { U lo,hi; } Bits;
typedef struct {
    U physical,steps,service,search;
    U start,spare;
    Bits center[10];
    U stream[];
} Job;
#define job ((const Job*)0x4800)
#define io ((volatile U*)0x10000)
#define INLINE static inline __attribute__((always_inline))
#define OP(NAME,K) INLINE U NAME(U a, U b) { U z; \
  __asm__ volatile(".insn r 0x2b, 0, " #K ", %0, %1, %2":"=r"(z):"r"(a),"r"(b));return z; }
OP(op0,0)
OP(op1,1)
OP(op2,2)
OP(op3,3)
#define B(n) n,n+1,n+1,n+2
#define C(n) B(n),B(n+1),B(n+1),B(n+2)
#define D(n) C(n),C(n+1),C(n+1),C(n+2)
static const unsigned char bits[256]={D(0),D(1),D(1),D(2)};
INLINE U count(U a) {
    return bits[a&255]+bits[(a>>8)&255]+bits[(a>>16)&255]+bits[a>>24];
}
INLINE U exchange(U a,U m,U n){return ((a&m)<<n)|((a>>n)&m);}
INLINE void encode(U a,U b,U *p){
    U t=exchange(b,0x55555555,1);
    U u=exchange(b,0x33333333,2),v=exchange(t,0x33333333,2);
    p[0]=a^b; p[1]=a^t; p[2]=a^u; p[3]=a^v;
    p[4]=a^exchange(b,0x0f0f0f0f,4); p[5]=a^exchange(t,0x0f0f0f0f,4);
    p[6]=a^exchange(u,0x0f0f0f0f,4); p[7]=a^exchange(v,0x0f0f0f0f,4);
}

enum { WIRED, BANK, TILE, PARALLEL, SPLIT, DUAL };
INLINE U packed(U a,U b,U *e,U mask,U design){
    U x=op0(a,b);
    if(!design && (KIND==DUAL || KIND==PARALLEL || !mask))return x>>24;
    U y=op1(a,b);
    U total=x>>24;
    if(KIND==SPLIT)total+=y>>24;
    if(!design && KIND==SPLIT)return total;
    e[0]=x&63; e[1]=(x>>6)&63;
    if(KIND==TILE || KIND==DUAL){
        U z=op2(a,b),w=op3(a,b);
        e[2]=y&63; e[3]=(y>>6)&63;
        e[4]=z&63; e[5]=(z>>6)&63;
        e[6]=w&63; e[7]=(w>>6)&63;
    }else{
        e[2]=(x>>12)&63; e[3]=(x>>18)&63;
        e[4]=y&63; e[5]=(y>>6)&63;
        e[6]=(y>>12)&63; e[7]=(y>>18)&63;
    }
    return total;
}
INLINE U difference(U a,U b,U method){
    return method==1 ? count(a^b):op2(a^b,0);
}

INLINE void run(U method){
    const U *p=job->stream;
    U mask=job->start,physical=method==0 ? job->physical:0;
    U encoded[10][8];
    U soft=method==1 || method==2 || KIND==WIRED;
    U writable=method==0 && (KIND==PARALLEL || KIND==SPLIT);
    if(writable && mask && op2(mask,0)){io[7]=1;return;}
    if(soft && (job->search || mask!=physical)){
        for(U c=0;c<10;c++)encode(job->center[c].lo,job->center[c].hi,encoded[c]);
    }
    for(U g=0;g<job->steps;g++){
        U add[8],missing[8],n=0,m=0;
        io[3]=g;
        for(U j=0;j<8;j++){
            U layer=1u<<j;
            if(!(mask&layer))add[n++]=j;
            else if(!((physical&layer) || writable))missing[m++]=j;
        }
        for(U part=0;part<2;part++){
            U correct[8]={0};
            U samples=part ? job->search:job->service;
            for(U i=0;i<samples;i++,p+=part ? 3:2){
                U minimum=~0u, best[8]={~0u,~0u,~0u,~0u,~0u,~0u,~0u,~0u};
                U point[8];
                if(soft && (part || m))encode(p[0],p[1],point);
                for(U c=0;c<10;c++){
                    U a=p[0]^job->center[c].lo,b=p[1]^job->center[c].hi,e[8];
                    U total=soft ? (method==0 ? op0(a,b) : method==2 ? op2(a,b) : count(a)+count(b))
                                 : packed(a,b,e,mask,part);
                    for(U h=0;h<m;h++){
                        U k=missing[h];
                        total+=soft ? difference(point[k],encoded[c][k],method):e[k];
                    }
                    if(!part){
                        U cost=(total<<4)|c;
                        if(cost<minimum)minimum=cost;
                    }else{
                        for(U h=0;h<n;h++){
                            U k=add[h];
                            U extra=soft ? difference(point[k],encoded[c][k],method):e[k];
                            U cost=((total+extra)<<4)|c;
                            if(cost<best[h])best[h]=cost;
                        }
                    }
                }
                if(!part)io[2]=minimum&15;
                else for(U h=0;h<n;h++)correct[h]+=((best[h]&15)==p[2]);
            }
            if(!part)io[8]=g;
            else if(samples){
                U win=0;
                for(U h=0;h<n;h++){
                    io[4]=(add[h]<<16)|correct[h];
                    if(correct[h]>correct[win])win=h;
                }
                mask|=1u<<add[win];
                io[5]=mask;
                if(writable){
                    // Check installed weights against one asymmetric test operand.
                    if(op2(mask,0)){io[7]=2;return;}
                    U v=op0(1,0)>>24;
                    if(KIND==SPLIT)v+=op1(1,0)>>24;
                    if(v!=9-n+1){io[7]=3;return;}
                }
                io[9]=g;
            }
        }
    }
    io[7]=0;
}
int main(void){
    io[1]=1;
    switch(io[0]){
    case 0:run(0);break;
    case 1:run(1);break;
    case 2:if(KIND==WIRED)run(2);else io[7]=5;break;
    default:io[7]=6;
    }
    return 0;
}
