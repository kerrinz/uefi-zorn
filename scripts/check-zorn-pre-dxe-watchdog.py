#!/usr/bin/env python3
"""Run the BootShim watchdog routine on an arm64 Mac with an in-process SMC stub."""
import subprocess
import tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as work_dir:
    work = Path(work_dir)
    assembly = work / 'call.S'
    assembly.write_text('''
.text
.global _call_watchdog
_call_watchdog:
    stp x21, x30, [sp, #-16]!
    mov x9, x0
    bl _ZornPreDxeWatchdog
    ldp x21, x30, [sp], #16
    ret
.macro ZornWatchdogSmc
    bl _mock_smc
.endm
#include "ZornPreDxeWatchdog.inc"
''')
    harness = work / 'check.c'
    harness.write_text('''
#include <assert.h>
#include <stdint.h>
#include <string.h>
struct reply { uint64_t status, enabled; };
static unsigned calls, fail_at, initially_enabled, enabled_at_end;
extern int call_watchdog(const unsigned char *);

struct reply mock_smc(uint64_t fn, uint64_t a, uint64_t b, uint64_t c,
                      uint64_t d, uint64_t e, uint64_t f, uint64_t g) {
    const unsigned expected[][3] = {{6,0,0},{5,2,0},{8,60000,65000},
                                    {7,0,0},{5,3,0},{6,0,0}};
    unsigned index = calls++;
    if (!initially_enabled && index) ++index;
    assert(index < 6 && fn == (0x86000000u | expected[index][0]));
    assert(a == expected[index][1] && b == expected[index][2]);
    assert(!(c | d | e | f | g));
    return (struct reply){calls == fail_at, index == 0 ? initially_enabled : enabled_at_end};
}
int main(void) {
    _Alignas(16) unsigned char sector[512] = {0};
    const uint32_t mode[] = {1, 0xfffffffe};
    memcpy(sector+0x180,"ZORNGHWD",8);
    memcpy(sector+0x188,mode,sizeof(mode));
    for (initially_enabled=0; initially_enabled<=1; ++initially_enabled) {
        unsigned length=5+initially_enabled;
        enabled_at_end=1;
        for (fail_at=0; fail_at<=length; ++fail_at) {
            calls=0;
            assert(call_watchdog(sector)==!!fail_at);
            assert(calls==(fail_at ? fail_at : length));
        }
        fail_at=0; calls=0; enabled_at_end=0;
        assert(call_watchdog(sector)==1 && calls==length);
    }
    for(unsigned byte=0x180; byte<0x190; ++byte) {
        calls=0; sector[byte]^=1;
        assert(call_watchdog(sector)==1 && calls==0);
        sector[byte]^=1;
    }
}
''')
    binary = work / 'check'
    subprocess.run(['clang', '-arch', 'arm64', '-I', root/'BootShim', assembly,
                    harness, '-Wall', '-Werror', '-o', binary], check=True)
    subprocess.run([binary], check=True)
