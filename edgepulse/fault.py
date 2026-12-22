"""Faults injected by guest software after a real simulated serial PCPI return.

    source tools/env.sh
    python3 -B -m edgepulse.fault --run runs/edge-fault
    python3 -B -m edgepulse.fault runs/edge-fault/fault.zip

The existing whole-CPU simulator is used unchanged. Reported cycles include
the test harness, deliberate substitutions and logging. Neither a board
fault nor a timing estimate for uninstrumented installation is implied.
"""
from argparse import ArgumentParser
import json
from pathlib import Path
from statistics import median
import struct
from zipfile import ZipFile

from tools.record import Run, require, save, sha
from pulse.receipts import digest, write
from .chips import LOCK
from .oracle import layer
from .serial_build import SOURCES


TAG = 'edge-fault-v1'
BASE = Path('edgepulse/serial.zip')
FLAGS = ['zig', 'cc', '-target', 'riscv32-freestanding', '-mcpu=generic_rv32', '-mabi=ilp32',
         '-ffreestanding', '-nostdlib', '-fno-stack-protector', '-O3', '-mno-relax',
         '-fomit-frame-pointer', '-g0', '-Wl,-T,src/link.ld', '-I.', '-DKIND=3', 'src/start.S']
PATTERNS = (0, 1, 2, 4, 1, 3)  # bench maps arm 4 to mode 1
SEED = 1069
PROGRAM = r"""
#define main unused_guest
#include "edgepulse/guest.c"
#undef main

// The simulated processor has already retired op0 with its true value.
// Change only its high byte and log the exact word given to known.h.
INLINE U inject(U a, U b, U *schedule, U delta) {
    U raw = op0(a,b);
    U applied = delta & (0u - (*schedule & 1u));
    *schedule >>= 1;
    U seen = raw ^ applied;
    io[3] = seen;
    return seen;
}
#define REPEAT 3
#define op0(a,b) inject((a),(b),&schedule,delta)
#define probe_failed(arg) check_requested(arg, U schedule, U delta)
#include "edgepulse/known.h"
#undef probe_failed
#undef op0

int main(void) {
    static const unsigned char patterns[6] = {0,1,2,4,1,3};
    const U *rows = (const U *)0x4800;
    io[1] = 1;
    U mode = io[0];
    if (mode >= 6) { io[7]=1; return 0; }
    U bits_to_flip = patterns[mode];
    io[5] = bits_to_flip;
    for (U i=0; i<512; ++i) {
        U row = rows[i];
        io[2] = row;
        if (op2((row >> 8) & 255, 0)) { io[7]=2; return 0; }
        U rejected = check_requested(row & 255, bits_to_flip, row & 0xff000000u);
        io[4] = rejected;
    }
    io[7] = 0;
    return 0;
}
"""


def neighbor(m):
    """Swap the first unequal adjacent bits. The two extreme masks have no peer."""
    boundary = (m ^ (m >> 1)) & 127
    return m ^ (3*(boundary & -boundary) if boundary else 1)


def response(requested, installed):
    """Reconstruct the complete native read independently of the firmware ROM."""
    d = (1 << 32) | 0xff00 | requested
    e = [layer(d, i) for i in range(8)]
    score = d.bit_count() + sum(v for i, v in enumerate(e) if (installed >> i) & 1)
    require(score < 256, 'probe overflow')
    return (score << 24) | sum(e[i] << (6*i) for i in range(4))


def jobs():
    rows = []
    for m in range(256):
        wrong = neighbor(m)
        good, bad = response(m, m), response(m, wrong)
        delta = good ^ bad
        require(delta and delta & 0xffffff == 0, 'indistinguishable scores')
        if m not in (0, 255):
            require(m.bit_count() == wrong.bit_count() and bad-good == 2 << 24, 'same-size swap')
        for installed in (m, wrong):
            rows.append(m | (installed << 8) | delta)
    return rows


def image(fw, rows):
    require(0 < len(fw) < 0x4800 and len(rows) == 512, 'test image layout')
    end = 0x4800 + 4*len(rows)
    return fw.ljust(0x4800, b'\0') + struct.pack('<512I', *rows) + bytes(32768-end), end


def parse(text):
    records = {}
    mode = None
    for line in text.splitlines():
        tag, *fields = line.split()
        values = tuple(map(int, fields))
        require(len(values) == {'M':1, 'E':5, 'R':8, 'Z':7}.get(tag)
                and all(0 <= v < 2**32 for v in values), 'trace format')
        if tag == 'M':
            require(mode is None and values[0] not in records, 'arm boundary')
            mode, = values
            records[mode] = []
        else:
            require(mode is not None, 'stray event')
            records[mode].append((tag, values))
            if tag == 'Z':
                mode = None
    require(mode is None and set(records) == {7, *range(6)} and list(records)[0] == 7
            and records[1] == records[4], 'boot, arms or sham')
    return records


def audit_arm(trace, fw, rows, pattern, prefix):
    cursor = custom = retired = 0
    last = previous = prefix-1
    used = 0

    def take(tag):
        nonlocal cursor
        require(cursor < len(trace) and trace[cursor][0] == tag, 'record order')
        cursor += 1
        return trace[cursor-1][1]

    def event(tag, value):
        nonlocal last, previous, retired, used
        k, observed, t, r, n = take('E')
        require((k, observed, n) == (tag, value, custom) and last < t
                and custom-used+1 <= r-retired <= t-previous, 'guest payload or event counters')
        last = previous = t
        retired, used = r, custom
        return t

    def operation(op, a, b, z):
        nonlocal custom, last
        start, end, pc, insn, lo, hi, value, wait = take('R')
        require(start > last and wait == int(op == 0) and end == start+3+wait
                and pc % 4 == 0 and pc+4 <= len(fw) and struct.unpack_from('<I',fw,pc)[0] == insn
                and insn & 0x707f == 43 and insn & 0xf80 and insn >> 25 == op
                and (lo,hi,value) == (a,b,z), 'raw PCPI response or timing')
        custom += 1
        last = end

    event(5, pattern)
    rejected = false_accept = false_reject = 0
    intervals = []
    witnesses = []
    for row in rows:
        start = event(2, row)
        requested, installed = row & 255, (row >> 8) & 255
        operation(2, installed, 0, 0)
        raw = response(requested, installed)
        opposite = response(requested, neighbor(requested) if installed == requested else requested)
        wanted = response(requested, requested) >> 24
        seen = []
        for i in range(3):
            operation(0, requested | 0xff00, 1, raw)
            word = opposite if pattern >> i & 1 else raw
            event(3, word)
            seen.append(word >> 24)
        decision = int(seen.count(wanted) < 2)
        intervals.append(event(4, decision)-start)
        rejected += decision
        false_accept += int(not decision and installed != requested)
        false_reject += int(decision and installed == requested)
        if requested == 1:
            witnesses.append(dict(requested=1, installed=installed, raw=raw >> 24,
                                  observed=seen, expected=wanted, rejected=bool(decision)))
    event(7, 0)
    cycles, r, count, loads, stores, fetch, waits = take('Z')
    require(cursor == len(trace) and cycles+prefix == last+1 and cycles > r == retired
            and count == custom == 4*len(rows) and waits == 3*len(rows)
            and loads >= len(rows) and stores >= 5*len(rows)+2 and fetch >= r
            and loads+stores+fetch <= cycles and cycles+prefix+8193 <= LOCK['limit_cycles'],
            'terminal counters or deadline')
    return dict(pattern=pattern, trials=len(rows), rejected=rejected, false_accept=false_accept,
                false_reject=false_reject, witnesses=witnesses, cycles=cycles,
                with_load=cycles+prefix+8193, calls=custom, waits=waits,
                instrumented_interval=[min(intervals), median(intervals), max(intervals)])


def analyze(text, fw):
    traces = parse(text)
    (e, boot), (z, (prefix, n, calls, loads, stores, fetch, waits)) = traces[7]
    require(e == 'E' and z == 'Z' and boot == (1,1,prefix-1,n,0) and calls == waits == 0
            and prefix > n > 0 and fetch >= n and stores > 0
            and loads+stores+fetch <= prefix, 'boot')
    rows = jobs()
    arms = {str(k): audit_arm(traces[k], fw, rows, schedule, prefix)
            for k, schedule in enumerate(PATTERNS)}
    for k, result in arms.items():
        expected = 256 if k == '5' else 0
        require(result['false_accept'] == result['false_reject'] == expected
                and result['rejected'] == 256, 'adversarial outcome changed')
    return dict(order=list(traces)[1:], prefix=prefix, arms=arms,
                single_fault_trials=sum(arms[k]['trials'] for k in '123'),
                same_size_wrong_per_arm=254)


def processor(base=BASE):
    with ZipFile(base) as z:
        meta = json.loads(z.read('serial/complete.json'))
    require(meta['fit'] and meta['sources'] == {p:sha(p) for p in SOURCES}, 'serial board inputs')
    return meta['files'][meta['attempt']+'/obj/Vsystem']


def sources(base=BASE):
    return {p:sha(base if p==str(BASE) else p) for p in ('edgepulse/fault.py', 'edgepulse/known.h', 'edgepulse/guest.c',
            'edgepulse/oracle.py', 'src/start.S', 'src/link.ld', 'tools/flat.py', str(BASE))}


def args(end):
    return list(map(str, [SEED, LOCK['limit_cycles'], end, '012345']))


def run(root, exe, base=BASE):
    require(sha(exe) == processor(base), 'simulator differs from serial evidence')
    r = Run(root)
    (root/'program.c').write_text(PROGRAM)
    r.call('compiler', *FLAGS, root/'program.c', '-o', root/'guest.elf', timeout=30)
    r.call('flat', 'python3', '-B', 'tools/flat.py', root/'guest.elf', root/'guest.bin', timeout=15)
    fw = (root/'guest.bin').read_bytes()
    ram, end = image(fw, jobs())
    (root/'image.bin').write_bytes(ram)
    log = r.call('sim', exe, root/'image.bin', root/'state', *args(end), timeout=60)
    entries = ['events.jsonl', 'program.c', 'guest.bin', 'image.bin', 'state', 'sim.out']
    report = dict(tag=TAG, sources=sources(base), simulator=sha(exe), results=analyze(log, fw),
                  files={p:sha(root/p) for p in entries})
    save(root/'result.json', report)
    with ZipFile(root/'fault.zip', 'x') as z:
        for name in [*entries, 'result.json']:
            write(z, name, (root/name).read_bytes())


def review(path, base=BASE):
    with ZipFile(path) as z:
        names = ['events.jsonl', 'program.c', 'guest.bin', 'image.bin', 'state', 'sim.out']
        require(z.namelist() == [*names, 'result.json'] and sum(f.file_size for f in z.infolist())
                < 8*1024**2, 'evidence members')
        report = json.loads(z.read('result.json'))
        files = {name:z.read(name) for name in names}
    require(report['tag'] == TAG and report['sources'] == sources(base) and
            report['simulator'] == processor(base) and files['program.c'] == PROGRAM.encode()
            and report['files'] == {k:digest(v) for k,v in files.items()}, 'trial identity')
    fw = files['guest.bin']
    ram, end = image(fw, jobs())
    commands = [json.loads(line) for line in files['events.jsonl'].splitlines()]
    require([v['stage'] for v in commands] == ['compiler', 'flat', 'sim']
            and all(v['exit'] == 0 and not v.get('timeout') and
                    0 < v['wall_s'] <= v['timeout_s']+1 and v['peak_rss_bytes'] > 0 for v in commands),
            'commands')
    compiler, flat, sim = [v['command'] for v in commands]
    root = Path(compiler[-3]).parent
    require(compiler == FLAGS + [str(root/'program.c'), '-o', str(root/'guest.elf')]
            and flat == ['python3','-B','tools/flat.py',str(root/'guest.elf'),str(root/'guest.bin')]
            and sim[1:] == [str(root/'image.bin'), str(root/'state'), *args(end)]
            and commands[-1]['stdout_sha'] == digest(files['sim.out'])
            and ram == files['image.bin'] and ram[:0x7800] in files['state'], 'job and checkpoint')
    result = analyze(files['sim.out'].decode(), fw)
    require(report['results'] == result, 'fault summary')
    return result


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument('--run', type=Path, help='new run directory')
    p.add_argument('--board', type=Path, default=BASE)
    p.add_argument('--exe', type=Path, default=Path('runs/edge-complete/serial/try0/obj/Vsystem'))
    p.add_argument('archive', type=Path, nargs='?', default=Path('edgepulse/fault.zip'))
    argv = p.parse_args()
    if argv.run:
        run(argv.run, argv.exe, argv.board)
    result = review(argv.run/'fault.zip' if argv.run else argv.archive,argv.board)
    print(TAG, result['single_fault_trials'], 'single substitutions, all decisions correct')
    print('First two replies corrupted', result['arms']['5']['witnesses'])


if __name__ == '__main__':
    main()
