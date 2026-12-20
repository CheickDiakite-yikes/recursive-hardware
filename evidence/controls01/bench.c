/* Packed exact synthesis over a bank of primary and pairwise gates and a final MUX.
 * The only task input is a sequence of truth tables. No target-specific code. */
typedef unsigned U;
typedef unsigned char Byte;
_Static_assert(sizeof(U)==4,"32-bit words");
#ifdef NATIVE
#include <stdio.h>
#include <stdlib.h>
static volatile U tasks[64], mode, inherited;
static volatile U sink; static void emit(U type,U data){ sink=(sink<<1)^type^data; }
#else
#define tasks ((const volatile U*)0x6800)
#define inherited tasks[62]
#define mode (*(volatile U*)0x10000)
static inline void emit(U type,U data){ ((volatile U*)0x10000)[type]=data; }
#endif

static const Byte lut[]={
#define P2(n) n,n+1,n+1,n+2
#define P4(n) P2(n),P2(n+1),P2(n+1),P2(n+2)
#define P6(n) P4(n),P4(n+1),P4(n+1),P4(n+2)
 P6(0),P6(1),P6(1),P6(2)
};
static inline U count(U x){
#ifdef SWAR
 x-=(x>>1)&0x55555555;
 x=(x&0x33333333)+((x>>2)&0x33333333);
 x=(x+(x>>4))&0x0f0f0f0f;
 x+=x>>8; return (x+(x>>16))&63;
#else
 return lut[x&255]+lut[(x>>8)&255]+lut[(x>>16)&255]+lut[x>>24];
#endif
}
#ifdef NATIVE
#define PC(f,a,b) count((f)==1?(a):(f)==2?((a)^(b)):((a)&(b)))
#else
#define PC(f,a,b) ({ U z; __asm__(".insn r 0x2b, " #f ", 0, %0, %1, %2" : "=r"(z) : "r"(a),"r"(b)); z; })
#endif
static const U var[5]={0xaaaaaaaa,0xcccccccc,0xf0f0f0f0,0xff00ff00,0xffff0000};
static U bank[35];
static void init(void){
 U n=0;
 for(U i=0;i<5;i++) bank[n++]=var[i];
 for(U i=0;i<5;i++) for(U j=i+1;j<5;j++){
   U a=var[i],b=var[j];
   bank[n++]=a&b; bank[n++]=a|b; bank[n++]=a^b;
 }
}
static inline __attribute__((always_inline)) void search(U hw){
 U nx=0,na=0, known=inherited;
 emit(2,0);
 /* Optimize errors + 3 for using a MUX. A good enough leaf prunes
    the whole bank of decompositions, changing the dynamic profile. */
 for(U k=1;k<=tasks[0];k++){
   U t=tasks[k], best=33, sol=0, total[35];
   for(U i=0;i<35;i++){
     U a=bank[i],diff=a^t;
     U err=(hw&2)?PC(2,a,t):(hw&1)?PC(1,diff,0u):count(diff);
     total[i]=err; nx++;
     if(err<best){best=err; sol=(255u<<16)|i;}
   }
   if(best>3){
     U low[5],high[5],li[5],hi[5];
     for(U s=0;s<5;s++) low[s]=high[s]=33;
     for(U i=0;i<35;i++){
       U diff=bank[i]^t;
       for(U s=0;s<5;s++){
         U mask=var[s];
         U h=(hw&4)?PC(4,diff,mask):(hw&1)?PC(1,diff&mask,0u):count(diff&mask);
         na++;
         if(h<high[s]){ high[s]=h; hi[s]=i; }
         if(total[i]-h<low[s]){ low[s]=total[i]-h; li[s]=i; }
       }
     }
     for(U s=0;s<5;s++){
       U err=high[s]+low[s]+3;
       if(err<best){best=err;sol=(s<<16)|(hi[s]<<8)|li[s];}
     }
   }
   emit(3,(best<<24)|sol);
 }
 /* Dynamic subexpression census. Marginal static instruction estimates
    (table/pop cost proxy). Alternatives are one new opcode at a time. */
 emit(4,nx); emit(5,na);
 U win=0,top=0;
 for(U id=1;id<=4;id<<=1){
   U hits=(id==1?((known&2)?0:nx)+((known&4)?0:na):id==2?nx:na);
   U gain=(known&id)?0:(id==1?(hits<<4)-hits:(known&1)?hits:hits<<4);
   emit(6,(id<<24)|gain);
   if(gain>top){ top=gain; win=id; }
 }
 emit(7,win);
}
#define VARIANT(n) static __attribute__((noinline)) void v##n(void){search(n);}
VARIANT(0) VARIANT(1) VARIANT(2) VARIANT(3)
VARIANT(4) VARIANT(5) VARIANT(6) VARIANT(7)
static void run(void){
 init(); emit(1,0);
 switch(mode){
#define ARM(n) case n: v##n(); break;
 ARM(0) ARM(1) ARM(2) ARM(3) ARM(4) ARM(5) ARM(6) ARM(7)
 }
}
#ifdef NATIVE
#endif
#include <time.h>
int main(int argc,char **argv){
 if(argc!=13) return 2;
 tasks[0]=12;
 for(int i=1;i<=12;i++)tasks[i]=strtoul(argv[i],0,16);
 mode=0; inherited=0;
 for(int rep=0;rep<7;rep++){
   for(int i=0;i<100;i++)run();
   struct timespec a,b;
   clock_gettime(CLOCK_MONOTONIC,&a);
   for(int i=0;i<10000;i++)run();
   clock_gettime(CLOCK_MONOTONIC,&b);
   printf("%lld %u\n",1000000000LL*(b.tv_sec-a.tv_sec)+b.tv_nsec-a.tv_nsec,sink);
 }
 return 0;
}
