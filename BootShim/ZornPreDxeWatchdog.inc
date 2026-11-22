// SPDX-License-Identifier: BSD-2-Clause-Patent
// Stackless BootShim subroutine. x9 points at the packaged FAT sector.
// The caller retains the entry argument in x19.
// Match the mode-1 sequence in ZornBootMemoryDxe::ArmEarlyWatchdog.
_ZornPreDxeWatchdog:
  mov   x21, x30
  adr   x10, _ZornWatchdogMarker
  ldp   x11, x12, [x10]
  ldp   x13, x14, [x9, #0x180]
  cmp   x11, x13
  ccmp  x12, x14, #0, eq
  b.ne  _ZornWatchdogFailure

  .macro ZornWatchdogCall function, arg1=0, arg2=0
  mov   w0, #\function
  movk  w0, #0x8600, lsl #16
  mov   w1, #\arg1
  mov   w2, #\arg2
  mov   x3, xzr
  mov   x4, xzr
  mov   x5, xzr
  mov   x6, xzr
  mov   x7, xzr
  ZornWatchdogSmc
  cbnz  x0, _ZornWatchdogFailure
  .endm

  ZornWatchdogCall 6
  tbz   x1, #0, 1f
  ZornWatchdogCall 5, 2
1:
  ZornWatchdogCall 8, 60000, 65000
  ZornWatchdogCall 7
  ZornWatchdogCall 5, 3
  ZornWatchdogCall 6
  tbz   x1, #0, _ZornWatchdogFailure
  mov   w0, #0
  ret   x21
_ZornWatchdogFailure:
  mov   w0, #1
  ret   x21
  .balign 8
_ZornWatchdogMarker:
  .ascii "ZORNGHWD"
  .long 1, 0xfffffffe
