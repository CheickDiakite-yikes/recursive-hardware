// Each physical implementation runs exactly this image. task[0] is installed
// topology metadata. Only the observed input and clean calibration words follow.
typedef unsigned U;
typedef U (*Kernel)(const U *, U);
#define task ((const volatile U*)0x6800)
#define io ((volatile U*)0x10000)
#define emit(k,v) (io[k]=(v))
#define FAST(n,x,y) ({ U z; __asm__(".insn r 0x2b, 0, %3, %0, %1, %2" : "=r"(z):"r"(x),"r"(y),"i"(n)); z; })
#define INLINE static inline __attribute__((always_inline))
#define NOINLINE static __attribute__((noinline))
INLINE U pop(U x) {
    x-=(x>>1)&0x55555555;
    x=(x&0x33333333)+((x>>2)&0x33333333);
    x=(x+(x>>4))&0x0f0f0f0f;
    x+=x>>8;
    return (x+(x>>16))&63;
}
INLINE U sample(U id,U policy,U x,U y){
    if(policy==2)return FAST(id,x,y);
    U s=2*id+1;
    U l=(x<<s)|(x>>(32-s));
    U r=(x>>s)|(x<<(32-s));
    U filtered=x^((x^l)&(x^r));
    if(policy==1)return FAST(8,filtered,y);
    return pop(filtered^y);
}
#define SCORE(i) sample(ID,PATH,p[2*(i)],p[2*(i)+1])
INLINE U block(U ID,U PATH,const U *p,U n){
    U total=0;
    for(;n;n-=UNROLL,p+=2*UNROLL){
        total+=SCORE(0);
#if UNROLL>=2
        total+=SCORE(1);
#endif
#if UNROLL>=4
        total+=SCORE(2)+SCORE(3);
#endif
#if UNROLL>=8
        total+=SCORE(4)+SCORE(5)+SCORE(6)+SCORE(7);
#endif
    }
    return total;
}
#define ONE(I,P) NOINLINE U kernel##I##P(const U *p,U n){return block(I,P,p,n);}
#define ROW(I) ONE(I,0) ONE(I,1) ONE(I,2)
ROW(0) ROW(1) ROW(2) ROW(3) ROW(4) ROW(5) ROW(6) ROW(7)
#define ALL(P) {kernel0##P,kernel1##P,kernel2##P,kernel3##P,kernel4##P,kernel5##P,kernel6##P,kernel7##P}
static const Kernel kernels[3][8]={ALL(0),ALL(1),ALL(2)};
NOINLINE void search(Kernel *run,const U *p){
    U best=~0u,next=~0u;
    emit(2,0);
    for(U i=0;i<8;++i){
        U loss=run[i](p,SCREEN);
        emit(3,(i<<24)|loss);
        U key=(loss<<3)|i;
        if(key<best){next=best;best=key;}
        else if(key<next)next=key;
    }
    U winner=~0u;
    for(U j=0;j<2;j++){
        U a=j?next:best;
        U i=a&7;
        U loss=(a>>3)+run[i](p+2*SCREEN,COUNT-SCREEN);
        emit(3,(i<<24)|loss);
        U key=(loss<<3)|i;
        if(key<winner)winner=key;
    }
    emit(7,((winner&7)<<24)|(winner>>3));
}
int main(void){
    emit(1,0);
    U mode=io[0],installed=task[0];
    Kernel run[8];
    for(U i=0;i<8;i++){
        U fast=mode==3 || (mode==2 && ((installed>>i)&1));
        run[i]=kernels[fast?2:(mode!=0)][i];
    }
    search(run,(const U*)(task+1));
    return 0;
}
