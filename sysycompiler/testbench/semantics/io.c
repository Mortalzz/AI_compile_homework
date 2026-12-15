// Fixed lengths supplied by the fixture; reject missing or duplicate I/O.
#include <stdio.h>
#include <stdlib.h>

static const int sizes[] = {INPUTS};
static size_t reads;
static int wrote;

static void check_output(void) {
    if (!wrote) _Exit(75);
}

int getfarray(float *p) {
    if (!reads && atexit(check_output)) exit(70);
    if (reads >= sizeof sizes / sizeof *sizes) exit(71);
    int n = sizes[reads++];
    if (fread(p, sizeof *p, n, stdin) != (size_t)n) exit(72);
    return n;
}

void putfarray(int n, const float *p) {
    if (wrote || n != OUTPUT || reads != sizeof sizes / sizeof *sizes) exit(73);
    if (fgetc(stdin) != EOF || ferror(stdin)) exit(74);
    if (fwrite(p, sizeof *p, n, stdout) != (size_t)n || fflush(stdout)) exit(76);
    wrote = 1;
}
