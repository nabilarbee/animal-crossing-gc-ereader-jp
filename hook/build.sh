#!/bin/sh
# Build the e-Reader+ hook (ARM7TDMI, THUMB code at 0x02008400) into build/hook.bin.
#
# Needs the GNU Arm Embedded toolchain (arm-none-eabi-gcc/as/ld/objcopy).
# The released binary was built with arm-none-eabi-gcc 13.2.1
# (Ubuntu 24.04 package gcc-arm-none-eabi 15:13.2.rel1-2). Other versions work,
# but produce a different binary.
set -e
cd "$(dirname "$0")"
OUT=${OUT:-../build}
mkdir -p "$OUT"
CF="-mcpu=arm7tdmi -mthumb -mthumb-interwork -Os -ffreestanding -fno-builtin -fno-tree-loop-distribute-patterns -nostdlib -Wall -Wno-unused-function"
arm-none-eabi-gcc $CF -c hook.c -o "$OUT/hook.o"
arm-none-eabi-as -mcpu=arm7tdmi stubs.s -o "$OUT/stubs.o"
LIBGCC=$(arm-none-eabi-gcc -mcpu=arm7tdmi -mthumb -print-libgcc-file-name)
arm-none-eabi-ld -T link.ld "$OUT/stubs.o" "$OUT/hook.o" "$LIBGCC" -o "$OUT/hook.elf" -Map "$OUT/hook.map"
arm-none-eabi-objcopy -O binary -j .text -j .data "$OUT/hook.elf" "$OUT/hook.bin"
echo "built $OUT/hook.bin ($(wc -c < "$OUT/hook.bin") bytes)"
