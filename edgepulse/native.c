// Native replay of four successive service/design windows. All setup,
// including the expanded centroids, belongs to each timed history.
#define _POSIX_C_SOURCE 200809L
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#if defined(__aarch64__) && defined(__ARM_NEON)
#include <arm_neon.h>
#define NEON 1
#else
#define NEON 0
#endif

enum { WINDOWS = 4, DESIGN = 128, SERVICE = 32, DIGITS = 10, LAYERS = 8,
       REPS = 64, SAMPLES = 16, METHODS = 1+NEON };
typedef struct {
    uint64_t service[SERVICE], examples[DESIGN];
    uint8_t labels[DESIGN];
} Window;
typedef struct {
    uint64_t centers[DIGITS];
    Window windows[WINDOWS];
} Input;
typedef struct {
    uint8_t choices[WINDOWS], masks[WINDOWS], scores[WINDOWS][LAYERS];
    uint8_t predictions[WINDOWS][SERVICE];
} Result;
typedef struct { uint32_t bits[LAYERS]; } Features;

_Static_assert(__BYTE_ORDER__ == __ORDER_LITTLE_ENDIAN__, "little-endian input");
_Static_assert(sizeof(Input) == 5712, "unexpected input layout");
_Static_assert(DESIGN < 256 && 64 + 32*WINDOWS < 256, "byte arithmetic overflow");

// XOR on bit indices is a sequence of swaps within each byte.
static inline uint32_t swap(uint32_t b, uint32_t m, int s) {
    return ((b & m) << s) | ((b >> s) & m);
}

static inline uint32_t selected(uint64_t x, int k) {
    uint32_t b = x >> 32;
    if (k & 1) b = swap(b, 0x55555555u, 1);
    if (k & 2) b = swap(b, 0x33333333u, 2);
    if (k & 4) b = swap(b, 0x0f0f0f0fu, 4);
    return (uint32_t)x ^ b;
}

static inline Features expand(uint64_t x) {
    Features p;
    p.bits[0] = x >> 32;
    p.bits[1] = swap(p.bits[0], 0x55555555u, 1);
    for (int k = 0; k < 2; ++k) p.bits[k+2] = swap(p.bits[k], 0x33333333u, 2);
    for (int k = 0; k < 4; ++k) p.bits[k+4] = swap(p.bits[k], 0x0f0f0f0fu, 4);
    for (int k = 0; k < LAYERS; ++k) p.bits[k] ^= (uint32_t)x;
    return p;
}

// Service needs at most three extra layers. Pack the first two into a
// single 64-bit popcount. No service label is present in the input file.
static void serve(const Window *w, const uint64_t *centers, const Features *codes,
                  int step, const uint8_t *choices, uint8_t *predictions) {
    uint64_t pair[DIGITS];
    for (int j = 0; j < DIGITS; ++j) {
        if (step) pair[j] = codes[j].bits[choices[0]];
        if (step >= 2) pair[j] |= (uint64_t)codes[j].bits[choices[1]] << 32;
    }
    for (int i = 0; i < SERVICE; ++i) {
        uint64_t x = w->service[i], extra = 0;
        if (step) extra = selected(x, choices[0]);
        if (step >= 2) extra |= (uint64_t)selected(x, choices[1]) << 32;
        uint32_t last = step == 3 ? selected(x, choices[2]) : 0;
        unsigned best = 256, digit = 0;
        for (int j = 0; j < DIGITS; ++j) {
            unsigned d = __builtin_popcountll(x ^ centers[j]);
            if (step) d += __builtin_popcountll(extra ^ pair[j]);
            if (step == 3) d += __builtin_popcount(last ^ codes[j].bits[choices[2]]);
            if (d < best) { best = d; digit = j; }
        }
        predictions[i] = digit;
    }
}

// E_k(x ^ c) is Hamming distance between parity features k of x and c.
// Each row and template is expanded once. Reuse every class's eight
// contributions both for the parent sum and all proposed successors.
static void scalar(const Window *w, const uint64_t *centers, const Features *codes,
                   unsigned mask, uint8_t *scores) {
    for (int i = 0; i < DESIGN; ++i) {
        uint64_t x = w->examples[i];
        Features p = expand(x);
        uint8_t best[LAYERS], digit[LAYERS];
        memset(best, 255, sizeof best);
        for (int j = 0; j < DIGITS; ++j) {
            unsigned d = __builtin_popcountll(x ^ centers[j]);
            uint8_t e[LAYERS];
            for (int k = 0; k < LAYERS; ++k) {
                e[k] = __builtin_popcount(p.bits[k] ^ codes[j].bits[k]);
                if (mask & (1u << k)) d += e[k];
            }
            for (int k = 0; k < LAYERS; ++k) {
                if (d + e[k] < best[k]) { best[k] = d + e[k]; digit[k] = j; }
            }
        }
        for (int k = 0; k < LAYERS; ++k) scores[k] += digit[k] == w->labels[i];
    }
}

#if NEON
static inline uint8x8_t distances(uint64_t x, uint64_t c, Features p, Features q,
                                 uint8x8_t enabled) {
    uint8x16_t lo = vcntq_u8(vreinterpretq_u8_u32(veorq_u32(
        vld1q_u32(p.bits), vld1q_u32(q.bits))));
    uint8x16_t hi = vcntq_u8(vreinterpretq_u8_u32(veorq_u32(
        vld1q_u32(p.bits+4), vld1q_u32(q.bits+4))));
    uint8x16_t halves = vpaddq_u8(lo, hi);
    uint8x8_t e = vpadd_u8(vget_low_u8(halves), vget_high_u8(halves));
    unsigned parent = __builtin_popcountll(x ^ c) + vaddv_u8(vand_u8(e, enabled));
    return vadd_u8(vdup_n_u8(parent), e);
}

static void neon(const Window *w, const uint64_t *centers, const Features *codes,
                 unsigned mask, uint8_t *scores) {
    const uint8x8_t bits = {1, 2, 4, 8, 16, 32, 64, 128};
    uint8x8_t enabled = vtst_u8(vdup_n_u8(mask), bits);
    uint8x8_t correct = vdup_n_u8(0);
    for (int i = 0; i < DESIGN; ++i) {
        uint64_t x = w->examples[i];
        Features p = expand(x);
        // The true class wins if its distance is strictly smaller than
        // every earlier class's, and no larger than any later class's.
        int y = w->labels[i];
        uint8x8_t earlier = vdup_n_u8(255), later = earlier;
        for (int j = 0; j < y; ++j)
            earlier = vmin_u8(earlier, distances(x, centers[j], p, codes[j], enabled));
        uint8x8_t target = distances(x, centers[y], p, codes[y], enabled);
        for (int j = y+1; j < DIGITS; ++j)
            later = vmin_u8(later, distances(x, centers[j], p, codes[j], enabled));
        uint8x8_t ok = vand_u8(vclt_u8(target, earlier), vcle_u8(target, later));
        correct = vsub_u8(correct, ok); // true is 0xff
    }
    vst1_u8(scores, correct);
}
#endif

__attribute__((noinline))
static void history(const Input *input, Result *out, int method) {
    Features codes[DIGITS];
    for (int j = 0; j < DIGITS; ++j) codes[j] = expand(input->centers[j]);
    unsigned mask = 0;
    for (int step = 0; step < WINDOWS; ++step) {
        const Window *w = &input->windows[step];
        serve(w, input->centers, codes, step, out->choices, out->predictions[step]);
        uint8_t scores[LAYERS] = {0};
#if NEON
        if (method) neon(w, input->centers, codes, mask, scores);
        else
#else
        (void)method;
#endif
            scalar(w, input->centers, codes, mask, scores);
        int winner = -1, n = 0;
        for (int k = 0; k < LAYERS; ++k) {
            if (mask & (1u << k)) continue;
            out->scores[step][n++] = scores[k];
            if (winner < 0 || scores[k] > scores[winner]) winner = k;
        }
        mask |= 1u << winner;
        out->masks[step] = mask;
        out->choices[step] = winner;
    }
}

static uint64_t now(void) {
    struct timespec ts;
    if (clock_gettime(CLOCK_MONOTONIC, &ts)) abort();
    return (uint64_t)ts.tv_sec * UINT64_C(1000000000) + ts.tv_nsec;
}

static void values(const uint8_t *v, int n) {
    putchar('[');
    for (int i = 0; i < n; ++i) printf("%s%u", i ? "," : "", (unsigned)v[i]);
    putchar(']');
}

int main(int argc, char **argv) {
    if (argc != 2) return 1;
    char magic[8];
    Input input;
    FILE *f = fopen(argv[1], "rb");
    if (!f || fread(magic, 1, 8, f) != 8 || memcmp(magic, "EDGEP64\1", 8) ||
        fread(&input, sizeof input, 1, f) != 1 || fgetc(f) != EOF || ferror(f)) return 2;
    fclose(f);
    for (int j = 0; j < WINDOWS; ++j)
        for (int i = 0; i < DESIGN; ++i)
            if (input.windows[j].labels[i] >= DIGITS) return 3;
    Result expected = {0}, actual = {0};
    history(&input, &expected, 0);
    uint64_t timings[METHODS+1][SAMPLES];
    for (int sample = -1; sample < SAMPLES; ++sample) {
        // Estimate clock + loop + compiler barrier cost without subtracting it.
        uint64_t start = now();
        for (int i = 0; i < REPS; ++i) __asm__ volatile("" : : "m"(actual) : "memory");
        uint64_t end = now();
        if (sample >= 0) timings[METHODS][sample] = end-start;
        for (int slot = 0; slot < METHODS; ++slot) {
            int method = (slot + sample + METHODS) % METHODS;
            start = now();
            for (int i = 0; i < REPS; ++i) {
                history(&input, &actual, method);
                // Force all outputs to materialize and input data to reload.
                __asm__ volatile("" : : "m"(actual) : "memory");
            }
            end = now();
            if (memcmp(&expected, &actual, sizeof actual) || end <= start) return 4;
            if (sample >= 0) timings[method][sample] = end-start;
        }
    }
    printf("{\"reps\":%d,\"batch_ns\":{", REPS);
    for (int m = 0; m <= METHODS; ++m) {
        printf("%s\"%s\":[", m ? "," : "", m == METHODS ? "empty" : m ? "neon" : "scalar");
        for (int j = 0; j < SAMPLES; ++j)
            printf("%s%" PRIu64, j ? "," : "", timings[m][j]);
        putchar(']');
    }
    printf("},\"choices\":"); values(expected.choices, WINDOWS);
    printf(",\"masks\":"); values(expected.masks, WINDOWS);
    printf(",\"predictions\":[");
    for (int j = 0; j < WINDOWS; ++j) {
        if (j) putchar(',');
        values(expected.predictions[j], SERVICE);
    }
    printf("],\"scores\":[");
    for (int j = 0; j < WINDOWS; ++j) {
        if (j) putchar(',');
        values(expected.scores[j], LAYERS-j);
    }
    puts("]}");
    return 0;
}
