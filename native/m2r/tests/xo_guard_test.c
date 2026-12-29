/* Host test of xo_guard.h: bash native/m2r/tests/run_xo_guard_test.sh */
#include <stdio.h>
#include "../xo_guard.h"
static int g_fail;
#define CHECK(c, what) do { if (!(c)) { printf("FAIL: %s\n", what); g_fail++; } } while (0)
static uint8_t g_fill;
static int rd_error(int p, intptr_t a, void *d, size_t n) { (void)p; (void)a; (void)d; (void)n; return -1; }
static int rd_untouched(int p, intptr_t a, void *d, size_t n) { (void)p; (void)a; (void)d; (void)n; return 0; }
static int rd_fill(int p, intptr_t a, void *d, size_t n) { (void)p; (void)a; memset(d, g_fill, n); return 0; }
static int rd_last(int p, intptr_t a, void *d, size_t n) { (void)p; (void)a; ((uint8_t *)d)[n - 1] = 0xc3; return 0; }
int main(void) {
    CHECK(xo_probe(rd_error, 1, 0) == XO_NOT_READY, "a failed read is not execute-only");
    CHECK(xo_probe(rd_untouched, 1, 0) == XO_EXEC_ONLY, "success without a byte written is execute-only");
    for (int f = 0; f < 256; f++) { /* real bytes, also when they equal one of the two fills, or are all zero */
        g_fill = (uint8_t)f;
        CHECK(xo_probe(rd_fill, 1, 0) == XO_READABLE, "real bytes are readable");
    }
    CHECK(xo_probe(rd_last, 1, 0) == XO_READABLE, "one written byte is enough");
    CHECK(xo_dmap_code_ok(0x13600007u) && xo_dmap_code_ok(0x04500005u), "13.60 and older: allowed");
    CHECK(!xo_dmap_code_ok(0x14000000u) && !xo_dmap_code_ok(0x14100000u) && !xo_dmap_code_ok(0x14420001u), "14.x: refused");
    CHECK(!xo_dmap_code_ok(0), "unknown firmware: refused");
    printf(g_fail ? "xo_guard: %d FAILED\n" : "xo_guard: all passed\n", g_fail);
    return g_fail != 0;
}
