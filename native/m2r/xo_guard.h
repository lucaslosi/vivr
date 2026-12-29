/* xo_guard.h - execute-only (XO) code on firmware 14.x.
 *
 * On 14.x a retail game's code pages can only be run, not read. Two things follow (HSgod/ViceTuner issues #117, #122 and
 * #129, windystrife/ps5-vicefx issue #44; consoles on 14.23 .. 14.42):
 *  - mdbg_copyout() on such a page returns 0 (success) and copies NOTHING. rd() clears its buffer first, so the code
 *    reads as zeros and looks like "another game version". The page protection does not tell either: a decrypted copy's
 *    code is marked 0x4 too and still reads fine. Only the untouched buffer shows it.
 *  - reading such a page through the kernel's direct map of physical memory stops the CONSOLE. So on these firmwares
 *    code is never reached that way, not even to look.
 * Pure C, host-tested (tests/xo_guard_test.c). */
#pragma once
#include <stddef.h>
#include <stdint.h>
#include <string.h>

/* may a process's CODE pages be read or written through the direct map on this firmware? (raw: kernel_get_fw_version();
 * 0 = it could not be read: no). Known good: up to 13.60. */
static inline int xo_dmap_code_ok(uint32_t raw_fw) {
    return raw_fw != 0 && raw_fw < 0x14000000u;
}

typedef int (*xo_read_fn)(int pid, intptr_t addr, void *dst, size_t n); /* mdbg_copyout's shape; 0 = success */

enum { XO_READABLE = 0, XO_NOT_READY = 1, XO_EXEC_ONLY = 2 };
/* what a read of [addr, addr + 32) does. Two reads over two different fills: a byte that keeps both fills was not
 * written. XO_EXEC_ONLY = both reads "worked" and no byte of either was written. */
static inline int xo_probe(xo_read_fn read, int pid, intptr_t addr) {
    uint8_t a[32], b[32];
    memset(a, 0x5a, sizeof(a));
    memset(b, 0xa5, sizeof(b));
    if (read(pid, addr, a, sizeof(a)) != 0 || read(pid, addr, b, sizeof(b)) != 0)
        return XO_NOT_READY;
    for (size_t i = 0; i < sizeof(a); i++)
        if (a[i] != 0x5a || b[i] != 0xa5)
            return XO_READABLE;
    return XO_EXEC_ONLY;
}
