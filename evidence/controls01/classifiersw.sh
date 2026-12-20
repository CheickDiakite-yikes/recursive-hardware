#!/bin/sh
set -eu
dest=$1
shift
zig cc -target riscv32-freestanding -mcpu=generic_rv32 -mabi=ilp32 -ffreestanding -nostdlib -fno-stack-protector -fno-unroll-loops -O3 -Wl,-T,src/link.ld -mno-relax "$@" src/start.S runs/controls01/classifier.c -o "$dest.elf"
python3 -B tools/flat.py "$dest.elf" "$dest.bin"
zig cc -target riscv32-freestanding -mcpu=generic_rv32 -mabi=ilp32 -ffreestanding -fno-stack-protector -fno-unroll-loops -O3 -mno-relax "$@" -S runs/controls01/classifier.c -o "$dest.s"
