// Warm native comparison. Each repetition starts from all 64 pixels.
#define _POSIX_C_SOURCE 200809L
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#if defined(__aarch64__) && defined(__ARM_NEON)
#include <arm_neon.h>
#define HAVE_NEON 1
#else
#define HAVE_NEON 0
#endif

enum { STEPS = 4, SERVICE = 32, DESIGN = 128, DIGITS = 10, LANES = 8,
       METHODS = 1 + HAVE_NEON, REPS = 64, SAMPLES = 15 };

typedef struct {
    uint64_t service[SERVICE], examples[DESIGN];
    uint8_t labels[DESIGN];
} Window;
typedef struct {
    uint64_t centers[DIGITS];
    Window windows[STEPS];
} Input;
typedef struct {
    uint64_t masks[STEPS];
    uint8_t predictions[STEPS][SERVICE], scores[STEPS][LANES];
} Result;

_Static_assert(__BYTE_ORDER__ == __ORDER_LITTLE_ENDIAN__, "input is little-endian");
_Static_assert(sizeof(Input) == 5712, "unexpected padding in input");
_Static_assert(DESIGN < 256, "scores must fit in bytes");

static inline unsigned closest(uint64_t x, const uint64_t *centers, uint64_t mask) {
    unsigned best = 65, prediction = 0;
    for (unsigned digit = 0; digit < DIGITS; ++digit) {
        unsigned distance = __builtin_popcountll((x ^ centers[digit]) & mask);
        if (distance < best) {
            best = distance;
            prediction = digit;
        }
    }
    return prediction;
}

static inline void direct(const Window *w, const uint64_t *centers,
                          uint64_t mask, uint8_t *scores) {
    for (int lane = 0; lane < LANES; ++lane) {
        uint64_t drop = UINT64_C(255) << (8 * lane);
        if (!(mask & drop)) continue;
        unsigned correct = 0;
        for (int i = 0; i < DESIGN; ++i)
            correct += closest(w->examples[i], centers, mask ^ drop) == w->labels[i];
        scores[lane] = correct;
    }
}

#if HAVE_NEON
// Each byte lane evaluates a different deletion. Count the eight bytes
// once per center, then subtract each byte from the broadcast parent sum.
static inline void neon(const Window *w, const uint64_t *centers,
                        uint64_t mask, uint8_t *scores) {
    uint8x8_t correct = vdup_n_u8(0);
    for (int i = 0; i < DESIGN; ++i) {
        uint8x8_t best = vdup_n_u8(65), prediction = vdup_n_u8(0);
        for (int digit = 0; digit < DIGITS; ++digit) {
            uint64_t bits = (w->examples[i] ^ centers[digit]) & mask;
            uint8x8_t counts = vcnt_u8(vcreate_u8(bits));
            uint8x8_t distances = vsub_u8(vdup_n_u8(vaddv_u8(counts)), counts);
            prediction = vbsl_u8(vclt_u8(distances, best), vdup_n_u8(digit), prediction);
            best = vmin_u8(distances, best);
        }
        // A true comparison returns 0xff. Subtraction increments that lane.
        correct = vsub_u8(correct, vceq_u8(prediction, vdup_n_u8(w->labels[i])));
    }
    vst1_u8(scores, correct);
}
#endif

__attribute__((noinline))
static void history(const Input *input, Result *result, int method) {
    uint64_t mask = UINT64_MAX;
    for (int step = 0; step < STEPS; ++step) {
        const Window *w = &input->windows[step];
        for (int i = 0; i < SERVICE; ++i)
            result->predictions[step][i] = closest(w->service[i], input->centers, mask);
        uint8_t scores[LANES];
#if HAVE_NEON
        if (method) neon(w, input->centers, mask, scores);
        else
#else
        (void)method;
#endif
            direct(w, input->centers, mask, scores);
        int best = -1, winner = 0, n = 0;
        for (int lane = 0; lane < LANES; ++lane) {
            if (!(mask & (UINT64_C(255) << (8 * lane)))) continue;
            result->scores[step][n++] = scores[lane];
            if (scores[lane] > best) {
                best = scores[lane];
                winner = lane;
            }
        }
        mask ^= UINT64_C(255) << (8 * winner);
        result->masks[step] = mask;
    }
}

static uint64_t now(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC, &t)) abort();
    return (uint64_t)t.tv_sec * UINT64_C(1000000000) + t.tv_nsec;
}

static void numbers(const uint8_t *values, int count) {
    putchar('[');
    for (int i = 0; i < count; ++i) printf("%s%u", i ? "," : "", (unsigned)values[i]);
    putchar(']');
}

int main(int argc, char **argv) {
    if (argc != 2) return 1;
    FILE *f = fopen(argv[1], "rb");
    char magic[8];
    Input input;
    if (!f || fread(magic, 1, 8, f) != 8 || memcmp(magic, "PULSE64\1", 8) ||
        fread(&input, sizeof input, 1, f) != 1 || fgetc(f) != EOF || ferror(f)) return 2;
    fclose(f);
    for (int j = 0; j < STEPS; ++j)
        for (int i = 0; i < DESIGN; ++i)
            if (input.windows[j].labels[i] >= DIGITS) return 3;

    Result expected = {0}, actual = {0};
    uint64_t times[METHODS][SAMPLES];
    history(&input, &expected, 0);
    for (int sample = -1; sample < SAMPLES; ++sample) {
        // Untimed warm-up, then alternate the order in each pair of batches.
        for (int slot = 0; slot < METHODS; ++slot) {
            int method = (slot + sample + METHODS) % METHODS;
            uint64_t start = now();
            for (int j = 0; j < REPS; ++j) {
                history(&input, &actual, method);
                // The compiler must materialize every output and reload the
                // next input. This emits no extra machine instructions.
                __asm__ volatile("" : : "m"(actual) : "memory");
            }
            uint64_t end = now();
            if (memcmp(&actual, &expected, sizeof actual) || end <= start) return 4;
            if (sample >= 0) times[method][sample] = end - start;
        }
    }
    printf("{\"reps\":%d,\"methods\":{", REPS);
    for (int m = 0; m < METHODS; ++m) {
        printf("%s\"%s\":[", m ? "," : "", m ? "neon" : "direct");
        for (int s = 0; s < SAMPLES; ++s)
            printf("%s%" PRIu64, s ? "," : "", times[m][s]);
        putchar(']');
    }
    printf("},\"masks\":[");
    for (int j = 0; j < STEPS; ++j) printf("%s%" PRIu64, j ? "," : "", expected.masks[j]);
    printf("],\"predictions\":[");
    for (int j = 0; j < STEPS; ++j) {
        if (j) putchar(',');
        numbers(expected.predictions[j], SERVICE);
    }
    printf("],\"scores\":[");
    for (int j = 0; j < STEPS; ++j) {
        if (j) putchar(',');
        numbers(expected.scores[j], LANES - j);
    }
    puts("]}");
    return 0;
}
