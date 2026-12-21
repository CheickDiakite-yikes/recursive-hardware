// Exact search over the original packed pair/triple input. TEST costs are timed.
// Bit j pays the first saving on row j, bit j+16 pays the second.
typedef unsigned U;
typedef struct { U key, mask, score, pad; } Item;

static inline __attribute__((always_inline)) U gain(U mask, const U *w) {
    U sum = 0;
    while (mask) {
        if (mask & 1) sum += *w;
        if (mask & 65536) sum += *w;
        mask = (mask >> 1) & 0x7fff7fff;
        ++w;
    }
    return sum;
}

int main(void) {
    volatile U *io = (volatile U *)0x10000;
    const U *data = (const U *)0x3010, *weights = (const U *)0x5000;
    U n = *(const volatile U *)0x3000;
    Item v[45];
    U m = 0, best = 0, selected[3] = {0};
    if (!n || n > 15) goto bad;
    for (U i = 0; i < n; ++i) {
        U x = data[i], pair = x >> 31;
        for (U t = pair; t < (pair ? 2 : 3); ++t) {
            U key = t == 0 ? x | (1u << 30) : t == 1 ? x & 0xfffff : x >> 10;
            U j = 0;
            while (j < m && v[j].key != key) ++j;
            if (j == m) v[m++] = (Item){ key, 0, 0 };
            U bit = 1u << i;
            if (v[j].mask & bit) continue;
            v[j].mask |= t ? bit : bit | (bit << 16);
            v[j].score += t ? weights[i] : weights[i] * 2;
        }
    }
    if (m < 3) goto bad;
#if TEST
    U a = 0, b = 0, c = 0;
    for (U i = 0; i < m; ++i) {
        U s = v[i].score;
        if (s > a) { c = b; b = a; a = s; }
        else if (s > b) { c = b; b = s; }
        else if (s > c) c = s;
    }
#endif
    for (U i = 0; i + 2 < m; ++i)
        for (U j = i + 1; j + 1 < m; ++j)
            for (U k = j + 1; k < m; ++k) {
                U score = gain(v[i].mask | v[j].mask | v[k].mask, weights);
#if LOG
                io[4] = score;
#endif
                if (score > best) {
                    best = score;
                    selected[0] = i; selected[1] = j; selected[2] = k;
#if TEST
                    if (best == a + b + c) goto done;
#endif
                }
            }
done:
    {
        U seen = 0;
        for (U t = 0; t < 3; ++t) {
            Item e = v[selected[t]];
            io[3] = e.key;
            io[4] = gain(e.mask & ~seen, weights);
            seen |= e.mask;
        }
        io[7] = best;
        for (;;) {}
    }
bad:
    io[7] = ~0u;
    for (;;) {}
}
