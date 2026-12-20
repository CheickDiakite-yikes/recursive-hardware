#!/usr/bin/env python3
"""Check 27 published QiMeng-CPU-v1 output equations, using Python 3.10+.

Run with --download to read 27 plain-text Verilog files from a pinned GitHub
revision into memory, or pass --rtl-dir PATH to use the cluster_1/rtl directory
of a local checkout. No packages, compiler, EDA software or GPU required.

Source: Shuyao Cheng et al., Automated CPU Design by Learning from Input-Output
Examples, IJCAI 2024. https://github.com/QiMeng-IPRC/QiMeng-cpu-v1
See code/demo/CPU/cluster_1/RISCV_32I.h and cvt.h for the bit numbering.
The test is independent of the authors' test vectors. It checks register x2
bits 26 down to 0 for five loads, assuming a supplied load value and no faults.
It does not check address calculation, alignment, timing, other bits, other
instructions, other clusters, or the manufactured chip.

Expected output with the pinned files:
  163,840 input cases x 27 bits = 4,423,680 comparisons
  0 mismatches. Negative control: 1,760 mismatches.
"""
import argparse
from pathlib import Path
import re
from urllib.request import urlopen

REV = '7a90772dd18e1ddafa69423a6771ca4abb429d8f'
URL = ('https://raw.githubusercontent.com/QiMeng-IPRC/QiMeng-cpu-v1/'
       + REV + '/code/result/CPU/cluster_1/rtl/')
BITS = range(69, 96)
LOADS = {0: (8, True), 1: (16, True), 2: (32, True),
         4: (8, False), 5: (16, False)}


def patterns():
    # 32 deterministic pairs of RAM values and prior x2 values per instruction.
    vals = [0x01010101, 0x07070707, 0xffffffff, 0xaabbccdd,
            0x11223344, 0x80008080, 0x7fff7f7f, 0]
    seed = 0x1324156
    while len(vals) < 32:
        seed ^= (seed << 13) & 0xffffffff
        seed ^= seed >> 17
        seed ^= (seed << 5) & 0xffffffff
        vals.append(seed)
    return vals


def load_value(word, width, signed):
    return int.from_bytes(word.to_bytes(4, 'little')[:width // 8],
                          'little', signed=signed) & 0xffffffff


def inputs_and_expected():
    vals = patterns()
    # Parallel bit planes. Bit k of a Python integer corresponds to case k.
    words = [bytearray() for _ in range(32)]
    old = [bytearray() for _ in range(32)]
    inst = [bytearray() for _ in range(32)]
    want = [bytearray() for _ in range(32)]

    def planes(values):
        return [sum(((v >> (31-j)) & 1) << i for i, v in enumerate(values))
                .to_bytes(4, 'little') for j in range(32)]

    src, prior = planes(vals), planes(vals[::-1])
    for funct3, (width, signed) in LOADS.items():
        written = planes([load_value(v, width, signed) for v in vals])
        for rd in range(32):
            for hi in range(32):
                opcode = (hi << 27) | (funct3 << 12) | (rd << 7) | 3
                for j in range(32):
                    words[j].extend(src[j])
                    old[j].extend(prior[j])
                    inst[j].extend(bytes([255 if (opcode >> (31-j)) & 1 else 0])*4)
                    want[j].extend(written[j] if rd == 2 else prior[j])

    case_count = 8 * len(words[0])
    inputs = {f'i[{j}]': 0 for j in range(1894)}
    for base, vec in [(64, old), (1696, inst), (1760, words)]:
        for j, plane in enumerate(vec):
            inputs[f'i[{base+j}]'] = int.from_bytes(plane, 'little')
    return inputs, {b: int.from_bytes(want[b-64], 'little') for b in BITS}, case_count


def simulate(source, inputs, mask):
    # Only parse this release's combinational one-bit assignments. No eval,
    # shelling out, or execution of fetched code. A general Verilog file won't work.
    wires = inputs.copy()
    literal = r'!?(?:i|l_\d+)\[\d+\]'
    term = rf'(?:{literal}|\({literal}(?:&{literal})?\))'
    expr = re.compile(rf'assign(o|l_\d+\[\d+\])=({term}(?:\|{term})*);')

    def read(name):
        if name.startswith('!'):
            return mask ^ wires[name[1:]]
        return wires[name]

    for line in reversed(source.splitlines()):
        if not line.lstrip().startswith('assign'):
            continue
        match = expr.fullmatch(''.join(line.split()))
        if not match:
            raise ValueError(f'Unsupported assignment: {line}')
        dest, rhs = match.groups()
        value = 0
        for item in rhs.split('|'):
            product = mask
            for name in item.strip('()').split('&'):
                product &= read(name)
            value |= product
        wires[dest] = value
    return wires['o']


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--download', action='store_true', help='Read from raw.githubusercontent.com')
    source.add_argument('--rtl-dir', type=Path, help='Local cluster_1/rtl folder')
    args = parser.parse_args()
    inputs, expected, n = inputs_and_expected()
    errors = negative = 0
    mask = (1 << n) - 1
    for b in BITS:
        name = f'module_output_bit_{b}.v'
        if args.download:
            with urlopen(URL + name, timeout=25) as resp:
                raw = resp.read(100000).decode('utf-8')
        else:
            raw = (args.rtl_dir / name).read_text(encoding='utf-8')
        if f'module module_output_bit_{b}(' not in raw or 'endmodule' not in raw:
            raise ValueError(f'Unexpected source file: {name}')
        actual = simulate(raw, inputs, mask)
        diff = (actual ^ expected[b]).bit_count()
        errors += diff
        if diff:
            print(f'Output {b} disagreed in {diff:,} cases.')
        if b == 88:
            # Deliberately read a neighboring load-data bit instead of bit 7.
            wrong = simulate(raw.replace('i[1784]', 'i[1785]'), inputs, mask)
            negative = (wrong ^ expected[b]).bit_count()
    print(f'{n:,} input cases x {len(BITS)} bits = {n * len(BITS):,} comparisons')
    print(f'{errors:,} mismatches. Negative control: {negative:,} mismatches.')
    if errors or negative != 1760:
        raise SystemExit('Result differs from the pinned reference run.')


if __name__ == '__main__':
    main()
