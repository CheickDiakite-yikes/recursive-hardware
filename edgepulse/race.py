"""Audit an exploratory split-processor firmware race.

Run from the repository root after building the split chip.

    source tools/env.sh
    python3 -B -m edgepulse.race --run runs/edge-race
    python3 -B -m edgepulse.race runs/edge-race/race.zip

Replay checks the restored job bytes, all event and PCPI tuples and the
recorded simulator counts. It does not recompile, reroute or remeasure.
"""
from argparse import ArgumentParser
import json
from pathlib import Path
import struct
from zipfile import ZipFile

from tools.record import require, Run, save, sha
from pulse.check import segments
from pulse.receipts import digest, write
from . import oracle
from .chips import FILES, KINDS, LOCK, guard
from .check import custom
from .run import INPUTS, dataset, memory


CASES = ('optical', 'semeion', 'zero')
PROBE = 0x269e10ea793d8893
COMPILE = ['zig', 'cc', '-target', 'riscv32-freestanding', '-mcpu=generic_rv32',
           '-mabi=ilp32', '-ffreestanding', '-nostdlib', '-fno-stack-protector', '-O3',
           '-mno-relax', '-fomit-frame-pointer', '-g0', '-Wl,-T,src/link.ld',
           '-DKIND='+str(KINDS.index('split')), 'src/start.S', 'edgepulse/race.c', '-o']


def reference():
    """Preserve the reference source except for the exact installation test."""
    old = """                    // Check installed weights against one asymmetric test operand.
                    if(op2(mask,0)){io[7]=2;return;}
                    U v=op0(1,0)>>24;
                    if(KIND==SPLIT)v+=op1(1,0)>>24;
                    if(v!=9-n+1){io[7]=3;return;}"""
    new = """                    if(op2(mask,0)){io[7]=2;return;}
                    if(probe_failed(mask)){io[7]=3;return;}"""
    original = Path('edgepulse/guest.c').read_text()
    require(original.count(old) == 1, 'reference probe changed')
    return original.replace(old, new).encode()


def expected(centers, windows, services):
    """Build the entire tape using the independent Python classifier."""
    events, calls, mask = [], [], 0

    def event(tag, value):
        events.append((tag, value, len(calls)))

    for step, (w, s) in enumerate(zip(windows, services, strict=True)):
        event(3, step)
        for (x, _), digit in zip(s, oracle.predictions(s, centers, mask), strict=True):
            for c in centers:
                calls.extend(custom('split', x ^ c, mask, False))
            event(2, digit)
        event(8, step)
        for x, _ in w:
            for c in centers:
                calls.extend(custom('split', x ^ c, mask, True))
        scores = oracle.scores(w, centers, mask)
        for layer in sorted(scores):
            event(4, (layer << 16) | scores[layer])
        mask |= 1 << min(scores, key=lambda k: (-scores[k], k))
        event(5, mask)
        calls.append((2, mask, 0))
        calls.extend(custom('split', PROBE, mask, False))
        event(9, step)
    event(7, 0)
    return events, calls


def audit(text, fw, centers, windows, services):
    """Arms 1 and 4 use real PCPI here, unlike the original software sham."""
    logs = segments(text)
    require(set(logs) == {7, 0, 1, 4} and logs[1] == logs[4], 'missing arm or sham drift')
    boot, idle, (prefix, r, n, l, b, f, q) = logs[7]
    require(not idle and n == q == 0 and boot == [(1, 1, prefix-1, r, 0)]
            and prefix > r > 0 and f >= r and b >= 1 and l+b+f <= prefix, 'boot')
    tape, calls = expected(centers, windows, services)
    result = dict(order=list(logs)[1:], prefix=prefix, calls=len(calls),
                  masks=[v for t, v, _ in tape if t == 5], arms={})
    for arm in (0, 1, 4):
        events, ops, (cycles, retired, n, loads, stores, fetch, waits) = logs[arm]
        require(n == len(ops) == len(calls) and len(events) == len(tape) and waits == 0
                and cycles > retired > len(tape) and retired == events[-1][3]
                and fetch >= retired and loads > 0 and stores >= len(tape)
                and loads+stores+fetch <= cycles and cycles+prefix == events[-1][2]+1
                and cycles+prefix+8193 <= LOCK['limit_cycles'], 'totals or deadline')
        previous, last, used = prefix-1, 0, 0
        times = {tag: [] for tag in (3, 8, 5, 9)}
        for (tag, value, t, r, c), want in zip(events, tape, strict=True):
            require((tag, value, c) == want and c-used+1 <= r-last <= t-previous,
                    'event, exposure or counters')
            previous, last, used = t, r, c
            if tag in times:
                times[tag].append(t)
        for op, (k, d, value) in zip(ops, calls, strict=True):
            issue, end, pc, code, a, b, z, stall = op
            require(prefix <= issue < end < prefix+cycles and stall == 0
                    and pc % 4 == 0 and pc+4 <= len(fw)
                    and struct.unpack_from('<I', fw, pc)[0] == code
                    and code & 0x707f == 43 and code >> 25 == k and code & 0xf80
                    and (b << 32 | a) == d and z == value, 'PCPI code, operands or result')
        result['arms'][str(arm)] = dict(
            cycles=cycles, with_load=cycles+prefix+8193, retired=retired,
            loads=loads, stores=stores, fetch=fetch,
            service=[b-a for a, b in zip(times[3], times[8], strict=True)],
            search=[b-a for a, b in zip(times[8], times[5], strict=True)],
            install=[b-a for a, b in zip(times[5], times[9], strict=True)])
    return result


def sources():
    return {p: sha(p) for p in [*INPUTS, 'edgepulse/race.c', 'edgepulse/race.py']}


def processor(info):
    require(info['fit'] and info['kind'] == 'split' and info['mask'] == 0 and
            info['sources'] == dict(files={p: sha(p) for p in FILES},
                                    kind='split', mask=0, seeds=LOCK['route_seeds'])
            and [r['seed'] for r in info['routes']] == LOCK['route_seeds']
            and all(r['mhz'] >= LOCK['common_mhz'] and all(
                r[k] <= cap for k, cap in LOCK['cap'].items()) for r in info['routes']),
            'split processor identity or cap')
    name = info['attempt']+'/obj/Vsystem'
    return name, info['files'][name]


def arguments(case, end):
    seed = LOCK['arm_seed'] + CASES.index(case)*10000 + KINDS.index('split')
    return list(map(str, [seed, LOCK['limit_cycles'], end, '014']))


def run(root, original):
    guard()
    board = original/'split-00'
    info = (board/'complete.json').read_bytes()
    path, hashed = processor(json.loads(info))
    exe = board/path
    require(sha(exe) == hashed, 'simulator changed')
    r = Run(root)
    (root/'board.json').write_bytes(info)
    (root/'race_reference.h').write_bytes(reference())
    r.call('compiler', *COMPILE, root/'guest.elf', '-I', root)
    r.call('flat', 'python3', '-B', 'tools/flat.py', root/'guest.elf', root/'guest.bin')
    fw = (root/'guest.bin').read_bytes()
    require(0 < len(fw) < 0x4800, 'firmware size')
    report = dict(sources=sources(), processor=hashed, results={})
    files = ['board.json', 'events.jsonl', 'guest.bin', 'race_reference.h']
    for case in CASES:
        c, w, s, _ = dataset(case)
        ram, end = memory(fw, 0, 0, w, s, c)
        image = root/(case+'.bin')
        image.write_bytes(ram)
        text = r.call(case, exe, image, root/(case+'.state'), *arguments(case, end), timeout=120)
        report['results'][case] = audit(text, fw, c, w, s)
        files.extend([case+'.state', case+'.out'])
    report['files'] = {name: sha(root/name) for name in files}
    save(root/'result.json', report)
    with ZipFile(root/'race.zip', 'x') as z:
        for name in files+['result.json']:
            write(z, name, (root/name).read_bytes())


def review(archive):
    guard()
    with ZipFile(archive) as z:
        report = json.loads(z.read('result.json'))
        files = {k: z.read(k) for k in report['files']}
        require(len(z.namelist()) == len(files)+1 and report['sources'] == sources()
                and all(digest(data) == report['files'][k] for k, data in files.items()),
                'race sources or archive changed')
    path, hashed = processor(json.loads(files['board.json']))
    require(hashed == report['processor'], 'simulator identity')
    fw = files['guest.bin']
    commands = [json.loads(row) for row in files['events.jsonl'].splitlines()]
    require([v['stage'] for v in commands] == ['compiler', 'flat', *CASES]
            and commands[0]['command'][:-3] == COMPILE and commands[0]['command'][-2] == '-I'
            and files['race_reference.h'] == reference()
            and commands[1]['command'][:3] == ['python3', '-B', 'tools/flat.py']
            and all(v['exit'] == 0 and not v.get('timeout') for v in commands), 'commands')
    results = {}
    for case, event in zip(CASES, commands[2:], strict=True):
        c, w, s, _ = dataset(case)
        ram, end = memory(fw, 0, 0, w, s, c)
        text = files[case+'.out']
        # The stack above 0x7800 can change during boot.
        require(ram[:0x7800] in files[case+'.state'] and digest(text) == event['stdout_sha']
                and event['command'][0].endswith('split-00/'+path)
                and event['command'][3:] == arguments(case, end), 'state or simulation')
        results[case] = audit(text.decode(), fw, c, w, s)
    require(report['results'] == results, 'race summary')
    return results


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument('archive', type=Path, nargs='?', default=Path('edgepulse/race.zip'))
    p.add_argument('--run', type=Path, help='new run directory')
    p.add_argument('--original', type=Path, default=Path('runs/edge-v1'))
    args = p.parse_args()
    if args.run:
        run(args.run, args.original)
    for name, row in review(args.run/'race.zip' if args.run else args.archive).items():
        print(name, row['masks'], row['calls'], 'calls per arm, fast and reference cycles',
              row['arms']['0']['cycles'], row['arms']['1']['cycles'])


if __name__ == '__main__':
    main()
