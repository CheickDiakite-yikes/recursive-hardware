// Same RV32I image on both ports. Mode is sampled once after the checkpoint.
// The included declarations and the packed search are extracted by study.py.
#include "common.h"
#include "packed.h"

#define FUNCTION static __attribute__((noinline))
typedef struct {
    U m,n;
    U missing[3],add[8];
    U center[10][8];
} Tables;

INLINE U missing(U total, const U *x, const U *ref, const Tables *t, U m) {
    // A count accepts two full 32-bit terms. Pad the last one with zeros.
    if (m) {
        U j=t->missing[0];
        U a=x[j]^ref[j];
        if (m==1) total+=op2(a,0);
        else {
            U k=t->missing[1];
            total+=op2(a,x[k]^ref[k]);
            if (m==3) {
                U h=t->missing[2];
                total+=op2(x[h]^ref[h],0);
            }
        }
    }
    return total;
}

// Unrolled service. In a tie, direct keeps the first (lowest) digit.
// The programmable score occupies the top byte. Drop its other lanes.
INLINE void batch(const U *p, const Tables *t, U m, U serial) {
    for (U i=0; i<32; ++i,p+=2) {
        U best=~0u, digit=0, x[8];
        if (m) encode(p[0],p[1],x);
        #pragma clang loop unroll(full)
        for (U c=0; c<10; ++c) {
            U a=p[0]^job->center[c].lo,b=p[1]^job->center[c].hi;
            U z=op0(a,b);
            if (serial) {
                U cost=(z & 0xff000000u)|c;
                if (cost<best) best=cost;
            } else {
                U cost=missing(z,x,t->center[c],t,m);
                if (cost<best) { best=cost; digit=c; }
            }
        }
        io[2]=serial ? best&15 : digit;
    }
}

// One routine per fixed number of absent layers. No benchmark identity is
// consulted. Counts are bounded by the three intermediate choices.
#define READER(name,m,s) FUNCTION void name(const U *p,const Tables *t,U g,U repeats){ \
    for (U r=0; r<repeats; ++r) { \
        io[3]=g; __asm__ volatile("" : : : "memory"); \
        batch(p,t,m,s); \
        __asm__ volatile("" : : : "memory"); io[8]=g; \
    } \
}
READER(wired0,0,0)
READER(wired1,1,0)
READER(wired2,2,0)
READER(wired3,3,0)
READER(programmable,0,1)

FUNCTION U wired_search(const U *p,U mask,const Tables *t) {
    U n=t->n,m=t->m,correct[8]={0};
    for (U i=0;i<128;i++,p+=3) {
        U best[8]={~0u,~0u,~0u,~0u,~0u,~0u,~0u,~0u}, point[8];
        encode(p[0],p[1],point);
        for (U c=0;c<10;c++) {
            U a=p[0]^job->center[c].lo,b=p[1]^job->center[c].hi;
            U total=missing(op0(a,b),point,t->center[c],t,m);
            for (U h=0;h<n;h++) {
                U k=t->add[h];
                U extra=op2(point[k]^t->center[c][k],0);
                U cost=((total+extra)<<4)|c;
                if (cost<best[h]) best[h]=cost;
            }
        }
        for (U h=0;h<n;h++) correct[h]+=((best[h]&15)==p[2]);
    }
    U win=0;
    for (U h=0;h<n;h++) {
        io[4]=(t->add[h]<<16)|correct[h];
        if (correct[h]>correct[win]) win=h;
    }
    return mask|1u<<t->add[win];
}

int main(void) {
    io[1]=1;
    U serial=!(io[0]&1);
    U mask=job->start, physical=job->physical, reps=job->spare;
    if (!reps || reps>3 || mask>=256 || (physical&mask)!=physical ||
        job->steps==0 || job->steps>4 || job->service!=32 || job->search!=128 ||
        bits[mask]+job->steps>4 || (serial && physical)) {
        io[7]=1; return 0;
    }
    if (serial && mask) {
        io[6]=mask;
        if (op2(mask,0) || probe_failed(mask)) { io[7]=5; return 0; }
        io[9]=bits[mask];
    }
    Tables t;
    if (!serial)
        for (U c=0;c<10;c++) encode(job->center[c].lo,job->center[c].hi,t.center[c]);
    const U *p=job->stream;
    for (U r=0; r<job->steps; ++r) {
        U g=bits[mask], n=mask ? reps : 1;
        if (serial) programmable(p,&t,g,n);
        else {
            t.n=t.m=0;
            for (U k=0;k<8;k++) {
                U bit=1u<<k;
                if (!(mask&bit)) t.add[t.n++]=k;
                else if (!(physical&bit)) t.missing[t.m++]=k;
            }
            switch (t.m) {
            case 0: wired0(p,&t,g,n); break;
            case 1: wired1(p,&t,g,n); break;
            case 2: wired2(p,&t,g,n); break;
            case 3: wired3(p,&t,g,n); break;
            default: io[7]=2; return 0;
            }
        }
        p+=64;
        mask=serial ? search(p,mask) : wired_search(p,mask,&t);
        p+=384;
        if (!mask) { io[7]=3; return 0; }
        io[5]=mask;
        if (serial && (op2(mask,0) || probe_failed(mask))) { io[7]=4; return 0; }
        io[9]=g;
    }
    io[7]=0;
    return 0;
}
