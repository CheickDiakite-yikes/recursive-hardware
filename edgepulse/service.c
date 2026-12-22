// Exploratory service replay. The same binary runs on two different cores.
#define main unused_guest
#include "edgepulse/guest.c"
#undef main
#define REPEAT 3
#include "edgepulse/known.h"

INLINE void serve(U shift, U pack) {
    io[3] = 4;
    __asm__ volatile("" : : : "memory");
    const U *p = job->stream;
    for (U i=0; i<128; ++i, p+=2) {
        U best = ~0u, digit = 0;
        #pragma clang loop unroll(full)
        for (U j=0; j<10; ++j) {
            U lo = p[0] ^ job->center[j].lo;
            U hi = p[1] ^ job->center[j].hi;
            U score = op0(lo,hi) >> shift;
            if (pack) {
                // Both scores fit in one byte for four layers. Putting
                // the digit below the score resolves ties by lowest index.
                U cost = (score << pack) | j;
                if (cost < best) best = cost;
            } else {
                // Preserve the score in its native field. A strict update
                // on ascending classes retains the lowest digit on ties.
                U cost = score << shift;
                if (cost < best) { best = cost; digit = j; }
            }
        }
        io[2] = pack ? best & 15 : digit;
    }
    __asm__ volatile("" : : : "memory");
    io[8] = 4;
}

// Keep mode dispatch and the serial write/readback outside markers 3..8.
#define KERNEL(name,shift,pack) static __attribute__((noinline)) void name(void) { serve(shift,pack); }
KERNEL(wired4,0,4)
KERNEL(wired24,0,24)
KERNEL(wired_direct,0,0)
KERNEL(serial4,24,4)
KERNEL(serial24,24,24)
KERNEL(serial_direct,24,0)

int main(void) {
    io[1] = 1;
    U mode = io[0] & 1;
    if (job->service!=128 || job->search || job->steps!=1 || job->start>255) {
        io[7] = 1;
        return 0;
    }
    U pack = job->spare;
    if (!mode) {
        U mask = job->start;
        io[5] = mask;
        if (op2(mask,0) || probe_failed(mask)) { io[7]=2; return 0; }
        io[9] = mask;
    }
    io[6] = pack;
    if (pack==4) { if (mode) wired4(); else serial4(); }
    else if (pack==24) { if (mode) wired24(); else serial24(); }
    else if (!pack) { if (mode) wired_direct(); else serial_direct(); }
    else { io[7]=3; return 0; }
    io[7] = 0;
    return 0;
}
