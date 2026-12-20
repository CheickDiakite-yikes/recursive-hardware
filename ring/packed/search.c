// Exact search with four interleaved circular registers and optional block screening.
typedef unsigned U;
typedef unsigned char Byte;
_Static_assert(sizeof(U)==4,"32-bit words");
#ifdef NATIVE
#include <stdio.h>
#include <stdlib.h>
static volatile U task[12],mode;
#ifdef BENCH
static volatile U sink;
static inline void emit(U k,U v){sink=(sink<<1)^k^v;}
#else
static inline void emit(U k,U v){printf("%u %u\n",k,v);}
#endif
#else
#define task ((const volatile U*)0x6800)
#define mode (*(volatile U*)0x10000)
static inline void emit(U k,U v){((volatile U*)0x10000)[k]=v;}
#endif

static inline U left(U c){return (c<<4)|(c>>28);}
static inline U right(U c){return (c>>4)|(c<<28);}
#define ALWAYS static __attribute__((always_inline)) inline
#define NOINLINE static __attribute__((noinline))
#define FASTSTEP(n,c,b) ({U w; __asm__(".insn r 0x2b, %3, %4, %0, %1, %2" : "=r"(w): "r"(c), "r"(b), "i"((n)>>7), "i"((n)&127)); w;})
typedef U (*step_fn)(U L,U C,U R,U B);
#include "bank.h"

ALWAYS U pop(U x){
#ifdef BYTE_LOOKUP
  return lut[x&255]+lut[(x>>8)&255]+lut[(x>>16)&255]+lut[x>>24];
#else
  x-=(x>>1)&0x55555555;
  x=(x&0x33333333)+((x>>2)&0x33333333);
  x=(x+(x>>4))&0x0f0f0f0f;
  x+=x>>8;
  return (x+(x>>16))&63;
#endif
}

ALWAYS U simulate(U c,U b,U path,step_fn apply,U depth){
  for(U t=0;;){
    U v=(path==3?apply(0,c,0,b):apply(left(c),c,right(c),b));
    b=c;c=v;
    if(++t==depth)break;
    PREFIX(path,c,b)
  }
  return c;
}

ALWAYS void design(U path){
  U depth=task[0];
  U best=2049,win=256;
  U head[11],prev[11],goal[11];
  for(U j=0;j<11;j++){
    U c=start[j],b=0;
    PREFIX(path,c,b)
    head[j]=c;prev[j]=b;goal[j]=task[1+j];
  }
#ifdef SCREEN
  // A target-dependent starting rule, computed in the timed region. Reuse
  // the exact first-block score rather than re-running it during pruning.
  U lead=0,min0=33;
  Byte initial[256];
  for(U i=0;i<256;i++){
    step_fn apply=(path==3?allhw:soft)[i];
    U x=simulate(head[0],prev[0],path,apply,depth);
    U e=pop(goal[0]^x);
    initial[i]=e;
    if(e<min0){min0=e;lead=i;}
  }
#endif
  for(U i=0;i<256;i++){
#ifdef SCREEN
    U id=i==0?lead:i==lead?0:i;
    U err=initial[id]<<3,used=1;
#else
    U id=i;
    U err=0,used=0;
#endif
    step_fn apply=(path==3?allhw:soft)[id];
    for(;used<11;){
#ifndef FULL
      if(err>best || (err==best && id>=win))break;
#endif
      U c=simulate(head[used],prev[used],path,apply,depth);
      err+=pop((goal[used]^c)&mask[used])<<weight[used];
      used++;
    }
    U take=err<best || (err==best && id<win);
    if(take){best=err;win=id;}
    emit(3,(id<<24)|(take<<23)|(used<<16)|err);
  }
  emit(7,(win<<24)|best);
}
NOINLINE void sw(void){design(0);}
NOINLINE void accelerated(void){design(1);}
NOINLINE void less(void){design(2);}
NOINLINE void programmable(void){design(3);}
NOINLINE void timed(void (*algorithm)(void)){
  emit(2,0);
  algorithm();
}
static void run(void){
  emit(1,0);
  switch(mode){
    case 0:timed(sw);break;
    case 1:timed(accelerated);break;
    case 2:timed(less);break;
    case 3:timed(programmable);break;
  }
}
#ifdef NATIVE
#ifdef BENCH
#include "bench.inc"
#else
int main(int argc,char** argv){
  if(argc!=2)return 2;
  mode=atoi(argv[1]);
  if(fread((void*)task,4,12,stdin)!=12||task[0]<1||task[0]>16)return 3;
  run();return 0;
}
#endif
#else
int main(void){run();return 0;}
#endif
