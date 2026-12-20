// Search all 256 admissible three-input update functions.
// The only variables compiled into a trial are incumbents already emitted by the guest.
typedef unsigned U;
typedef unsigned char Byte;
_Static_assert(sizeof(U)==4, "32-bit unsigned required");
#ifdef NATIVE
#include <stdio.h>
#include <stdlib.h>
static U task[12],mode;
static inline void emit(U k,U v){printf("%u %u\n",k,v);}
#else
#define task ((const volatile U*)0x6800)
#define mode (*(volatile U*)0x10000)
static inline void emit(U k,U v){((volatile U*)0x10000)[k]=v;}
#endif
static inline U left(U c){return ((c&0x7f7f7f7fu)<<1)|((c&0x80808080u)>>7);}
static inline U right(U c){return ((c&0xfefefefeu)>>1)|((c&0x01010101u)<<7);}
#define ALWAYS static __attribute__((always_inline)) inline
#define NOINLINE static __attribute__((noinline))
#define FASTSTEP(n,c,b) ({U w; __asm__(".insn r 0x2b, %3, %4, %0, %1, %2" : "=r"(w): "r"(c), "r"(b), "i"((n)>>7), "i"((n)&127)); w;})
// Dynamic suffix routines receive precomputed neighborhoods. Compilers can
// inline all learned prefix rules, including those run entirely in software.
typedef U (*step_fn)(U L,U C,U R,U B);
#include "bank.h"

static inline U pop(U x){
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

ALWAYS void design(U path){
  emit(2,0);
  U depth=task[0];
  U best=2049,win=256;
  U head[11],prev[11],goal[11];
  // Factor out the part of the computation shared by every candidate.
  for(U j=0;j<11;j++){
    U c=start[j],b=0;
    PREFIX(path,c,b)
    head[j]=c;prev[j]=b;goal[j]=task[1+j];
  }
  for(U i=0;i<256;i++){
    U id=order[i];
    step_fn apply=(path==3?allhw:soft)[id];
    U err=0,used=0;
    for(U j=0;j<11;j++){
      U c=head[j],b=prev[j];
      for(U t=0;;){
        U v=(path==3?apply(0,c,0,b):apply(left(c),c,right(c),b));
        b=c;c=v;
        if(++t==depth)break;
        PREFIX(path,c,b)
      }
      err+=pop((goal[j]^c)&mask[j])<<weight[j];
      used++;
#ifndef FULL
      if(err>best || (err==best && id>=win))break;
#endif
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
static void run(void){
  emit(1,0);
  switch(mode){
    case 0:sw();break;
    case 1:accelerated();break;
    case 2:less();break;
    case 3:programmable();break;
  }
}
#ifdef NATIVE
int main(int argc,char** argv){
  if(argc!=2)return 2;
  mode=atoi(argv[1]);
  if(fread(task,4,12,stdin)!=12||task[0]<1||task[0]>16)return 3;
  run();return 0;
}
#else
int main(void){run();return 0;}
#endif
