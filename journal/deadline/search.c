// Same 32 KiB image on both processors. No case or winner constants.
#include "common.h"
#define REPEAT 3
#include "edgepulse/known.h"
INLINE U feature(U x, U y, U k) {
    if (k&1) y=exchange(y,0x55555555,1);
    if (k&2) y=exchange(y,0x33333333,2);
    if (k&4) y=exchange(y,0x0f0f0f0f,4);
    return x^y;
}

INLINE U trial(U m) {
    U mask=job->start;
    if (mask>=256 || bits[mask]!=1 || job->search!=128 || job->service!=0) return 1;
    U old=0, win=8, high=0, src[128], ref[10];
    if (m==2 && (op2(mask,0) || probe_failed(mask))) return 2;
    if (m==1) {
        while (!((mask >> old) & 1)) ++old;
        for(U c=0;c<10;c++) ref[c]=feature(job->center[c].lo,job->center[c].hi,old);
        const U *p=job->stream;
        for(U i=0;i<128;i++,p+=3) src[i]=feature(p[0],p[1],old);
    }
    for (U k=0;k<8;k++) if (!(mask&(1u<<k))) {
        U correct=0, templates[10];
        if (m!=2)
            for(U c=0;c<10;c++) templates[c]=feature(job->center[c].lo,job->center[c].hi,k);
        const U *p=job->stream;
        U shift=6*(k&3);
        for(U i=0;i<128;i++,p+=3) {
            U point=m==2?0:feature(p[0],p[1],k);
            U best=~0u;
            for(U c=0;c<10;c++) {
                U a=p[0]^job->center[c].lo, b=p[1]^job->center[c].hi;
                U score;
                if(m==2) {
                    U packed=k>=4?op1(a,b):op0(a,b);
                    score=(packed>>24)+((packed>>shift)&63);
                } else {
                    U first=m==1 ? op2(a,b):op0(a,b);
                    score=first+op2(point^templates[c],m==1 ? src[i]^ref[c]:0);
                }
                U cost=(score<<4)|c;
                if(cost<best)best=cost;
            }
            correct+=((best&15)==p[2]);
        }
        if(win==8 || correct>high) { high=correct; win=k; }
        io[4]=(k<<24)|(correct<<16)|(win<<8)|high;
    }
    io[5]=mask|(1u<<win);
    return 0;
}

int main(void) {
    io[1]=1;
    U mode=io[0];
    io[7]=mode==0 ? trial(0): mode==1 ? trial(1):trial(2);
    return 0;
}
