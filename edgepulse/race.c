// Same split processor, same RAM and same selected-layer installation.
// Arm 0 packs four simultaneous comparisons into one RV32I register.
// Arms 1 and 4 both execute the reference from guest.c. race.py generates
// race_reference.h by replacing only its old probe with the shared one.
static inline __attribute__((always_inline)) unsigned probe_failed(unsigned mask);
#define main guest_main
#include "race_reference.h"
#undef main
_Static_assert(KIND == SPLIT && sizeof(U) == 4, "split RV32 only");

typedef struct { U x, y; } Banks;
enum { FIELDS = 0x7df7dfu };

// Each bank has 16 distinct subset sums on this input. Test the two
// high bytes separately so even a wrong mask of equal size is visible.
INLINE U probe_failed(U mask) {
    static const unsigned char low[16] =
        {0,18,10,28,14,32,24,42,16,34,26,44,30,48,40,58};
    static const unsigned char high[16] =
        {0,16,18,34,14,30,32,48,10,26,28,44,24,40,42,58};
    U x = op0(0x793d8893u,0x269e10eau) >> 24;
    U y = op1(0x793d8893u,0x269e10eau) >> 24;
    return (x ^ (30u + low[mask & 15])) | (y ^ high[(mask >> 4) & 15]);
}

// Each E_k counts mismatches after a permutation. Thus all E_k have
// identical parity, popcount(d) mod 2. Write each E_k = 2*q_k+p, with
// 0 <= q_k <= 16. The sixth bit of each q_k is free for comparison.
INLINE int parent_plus_parity(Banks b) {
    return (int)((b.x >> 24) + (b.y >> 24) + (b.x & 1));
}

INLINE U required(U mask) {
    U r = 0;
    for (U k = 0; k < 4; ++k)
        if (!(mask & (1u << k))) r |= 32u << (6*k);
    return r;
}

INLINE Banks correct(const U *row, Banks live) {
    Banks all[10];
    // Keep the PCPI call order fixed even if a class loses on all lanes.
    #pragma clang loop unroll(full)
    for (U j = 0; j < 10; ++j) {
        U a = row[0] ^ job->center[j].lo, b = row[1] ^ job->center[j].hi;
        all[j].x = op0(a,b);
        all[j].y = op1(a,b);
    }
    U label = row[2];
    Banks target = all[label];
    int t = parent_plus_parity(target);
    U tx = (target.x >> 1) & FIELDS, ty = (target.y >> 1) & FIELDS;
    for (U j = 0; j < 10; ++j) {
        if (j == label) continue;
        Banks other = all[j];
        // The true digit must beat earlier digits strictly. A tie against
        // a later digit suffices. The largest q difference is 16.
        int delta = parent_plus_parity(other) - t - (j < label);
        if (delta >= 32) continue;
        if (delta < -32) return (Banks){0,0};
        // 32+floor(delta/2) lies in [16,47]. Adding q_other and
        // subtracting q_target stays in [0,63] without interlane carry
        // or borrow. The flag at bit 5 tests whether the result is >=32.
        U repeated = (U)(delta + 64) >> 1;
        repeated |= repeated << 6;
        repeated |= repeated << 12;
        live.x &= repeated + ((other.x >> 1) & FIELDS) - tx;
        live.y &= repeated + ((other.y >> 1) & FIELDS) - ty;
        if (!(live.x | live.y)) break;
    }
    return live;
}

INLINE void service(const U *p, U mask) {
    for (U i = 0; i < job->service; ++i, p += 2) {
        U best = ~0u;
        #pragma clang loop unroll(full)
        for (U j = 0; j < 10; ++j) {
            U a = p[0] ^ job->center[j].lo, b = p[1] ^ job->center[j].hi;
            U total = op0(a,b) >> 24;
            if (mask) total += op1(a,b) >> 24;
            U cost = (total << 4) | j;
            if (cost < best) best = cost;
        }
        io[2] = best & 15;
    }
}

INLINE U search(const U *p, U mask) {
    Banks live = {required(mask), required(mask >> 4)};
    U x02 = 0, x13 = 0, y02 = 0, y13 = 0;
    for (U i = 0; i < job->search; ++i, p += 3) {
        if (p[2] >= 10) return 0;
        Banks ok = correct(p, live);
        // Two 12-bit-spaced counters per register. At most 128 hits.
        x02 += ok.x & 0x020020u;
        x13 += ok.x & 0x800800u;
        y02 += ok.y & 0x020020u;
        y13 += ok.y & 0x800800u;
    }
    U scores[8] = {
        (x02 >> 5) & 255, (x13 >> 11) & 255, x02 >> 17, x13 >> 23,
        (y02 >> 5) & 255, (y13 >> 11) & 255, y02 >> 17, y13 >> 23
    };
    U winner = 8;
    for (U k = 0; k < 8; ++k) if (!(mask & (1u << k))) {
        io[4] = (k << 16) | scores[k];
        if (winner == 8 || scores[k] > scores[winner]) winner = k;
    }
    return mask | (1u << winner);
}

INLINE void race(void) {
    const U *p = job->stream;
    if (job->start || job->physical || job->steps != 4 ||
        job->service != 32 || job->search != 128) { io[7] = 8; return; }
    U mask = 0;
    for (U g = 0; g < 4; ++g) {
        io[3] = g;
        service(p, mask);
        p += 2*job->service;
        io[8] = g;
        mask = search(p, mask);
        if (!mask) { io[7] = 9; return; }
        p += 3*job->search;
        io[5] = mask;
        if (op2(mask,0)) { io[7] = 2; return; }
        if (probe_failed(mask)) { io[7] = 3; return; }
        io[9] = g;
    }
    io[7] = 0;
}

int main(void) {
    io[1] = 1;
    switch (io[0]) {
    case 0: race(); break;
    case 1: run(0); break;
    default: io[7] = 6;
    }
    return 0;
}
