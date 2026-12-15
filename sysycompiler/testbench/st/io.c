#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <time.h>

// Linked separately from the SysY/tensor assembly. Each guest runs once.
static int dims[3], reads;
static int64_t start;

static int64_t ns(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC, &t)) exit(70);
    return t.tv_sec * INT64_C(1000000000) + t.tv_nsec;
}

int getfarray(float *p) {
    if (!reads && (fread(dims, sizeof(int), 3, stdin) != 3 ||
                   dims[0] != M || dims[1] != K || dims[2] != N)) exit(71);
    if (reads >= 2) exit(72);
    int count = reads++ ? K*N : M*K;
    if (fread(p, sizeof(float), count, stdin) != (size_t)count) exit(73);
    if (reads == 2) {
        if (fgetc(stdin) != EOF || ferror(stdin)) exit(74);
        start = ns();
    }
    return count;
}

void putfarray(int count, const float *p) {
    int64_t elapsed = ns() - start;
    if (reads != 2 || count != M*N || elapsed <= 0) exit(75);
    if (fwrite(p, sizeof(float), count, stdout) != (size_t)count || fflush(stdout)) exit(76);
    fprintf(stderr, "%ld\n", (long)elapsed);
}
