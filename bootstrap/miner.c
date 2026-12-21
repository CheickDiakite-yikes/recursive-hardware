// A single position-independent RV32I function. Data is a separate immutable
// image of the binary being mined and retirement counts indexed by word PC.
typedef unsigned U;
static inline U opcode(U w) { return w & 127; }
static inline U dest(U w) { return (w >> 7) & 31; }
static inline U sources(U w) {
    U mask = 1u << ((w >> 15) & 31);
    if (opcode(w) != 19) mask |= 1u << ((w >> 20) & 31);
    return mask & ~1u;  // x0 is a constant
}
static inline int eligible(U w) {
    return opcode(w) == 19 || opcode(w) == 51 || opcode(w) == 43;
}
int main(void) {
    const U *code = (const U *)0x3010, *freq = (const U *)0x5000;
    unsigned char *entry = (unsigned char *)0x7000;
    volatile U *io = (volatile U *)0x10000;
    U n = *(const volatile U *)0x3000;
    U best = 0, winner = 0;
    for (U i = 0; i < n; ++i) entry[i] = 0;
    for (U i = 0; i < n; ++i) {
        U w = code[i];
        // Direct PC-relative targets. The loader checks all offsets.
        if (opcode(w) == 99) {
            U delta = ((w >> 9) & 7) | ((w >> 22) & 504)
                    | ((w & 128) << 2) | ((U)((int)w >> 31) << 10);
            entry[i + delta] = 1;
        } else if (opcode(w) == 111) {
            U delta = ((w >> 22) & 511) | ((w >> 11) & 512)
                    | ((w >> 2) & 0x3fc00) | ((U)((int)w >> 31) << 18);
            entry[i + delta] = 1;
        }
    }
    for (U i = 0; i < n; ++i) {
        U w = code[i], rd = dest(w), count = freq[i];
        if (!count || !eligible(w) || !rd) continue;
        U inputs = sources(w), result = 1u << rd;
        for (U j = i+1; j < n && j <= i+2; ++j) {
            U next = code[j];
            if (entry[j] || !eligible(next) || dest(next) != rd) break;
            U read = sources(next);
            if (!(read & result)) break;
            inputs |= read & ~result;
            U rest = inputs & (inputs-1);
            if (rest & (rest-1)) break;
            U score = j == i+1 ? count : count+count;
            U site = (i << 8) | (j-i+1);
            io[3] = site;
            io[4] = score;
            if (score > best) { best = score; winner = site; }
        }
    }
    io[7] = winner;
    for (;;) {}
}
