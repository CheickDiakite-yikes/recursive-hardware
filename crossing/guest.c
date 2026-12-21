// All batches are processed on the guest. Every intermediate plan does real work.
typedef unsigned U;
typedef void (*job)(U*,U,U);
typedef void (*trade)(void);
#include "plans.h"
#define stream ((volatile U*)0x6800)
#define policy ((volatile U*)0x7000)
#define state ((U*)0x7500)
#define io ((volatile U*)0x10000)
int main(void) {
    io[1]=0;
    U mode=io[0], pos=0, age=0, last=2;
    io[2]=0;
#ifndef ROM
    if (mode==1) { init16(); pos=16; } else init0();
#endif
    for (U t=0;t<EPOCHS;t++) {
        U a=stream[t], h=a?6*REPS:7*REPS, l=a?5*REPS:3*REPS;
#ifdef ROM
        run0(state,h,l);
#else
        if (mode==0) run0(state,h,l);
        else if (mode==1) run16(state,h,l);
        else {
            age=a==last?(age<7?age+1:7):0;
            last=a;
            U context=(a<<3)+age;
            U dest=policy[(context<<4)+context+pos];
            if (dest>pos) up[pos]();
            if (dest<pos) down[dest]();
            pos=dest;
            plans[pos](state,h,l);
        }
#endif
        io[3]=pos;
    }
    for (U i=0;i<24;i++) io[4]=state[i];
    io[7]=pos;
    return 0;
}
