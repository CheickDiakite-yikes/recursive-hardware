"""Exploratory G4 service comparison on 128 reused service images per case.

    source tools/env.sh
    python3 -B -m edgepulse.service --run runs/edge-service
    python3 -B -m edgepulse.service runs/edge-service/service.zip

One RV32I binary, two physical designs and separate checkpoints. Compare
markers 3..8 inclusive of guest prediction stores. The serial installation
and three reads occupy markers 5..9 before service. No service labels are
serialized. The two arms on each processor are duplicate controls.
The spare header word chooses pack4, pack24 or a separate winning index.
Per-device minima are post hoc and every matched comparison is retained.
"""
from argparse import ArgumentParser
import json
from pathlib import Path
import struct
from zipfile import ZipFile

from tools.record import Run, require, save, sha
from pulse.receipts import digest, write
from . import oracle
from .chips import FILES, LOCK, guard
from .fault import FLAGS
from .run import dataset, memory
from .serial_build import SOURCES


PRIMARY = Path('edgepulse/evidence.zip')
SERIAL = Path('edgepulse/serial.zip')
CASES = ('optical', 'semeion', 'zero')
MODES = {'wired':'14', 'serial':'02'}
VARIANTS = {'pack4':4, 'pack24':24, 'direct':0}
TAG = 'edge-service-v1'
COMPILE = [*FLAGS, 'edgepulse/service.c', '-o']


def sources(primary, serial):
    return dict(primary=sha(primary), serial=sha(serial), files={p:sha(p) for p in [
        'edgepulse/service.py', 'edgepulse/service.c', 'edgepulse/guest.c',
        'edgepulse/known.h', 'edgepulse/run.py', 'edgepulse/oracle.py',
        'src/start.S', 'src/link.ld', 'tools/flat.py', 'pulse/build.py']})


def boards(primary, serial):
    guard()
    def processor(archive, name, files):
        entry = json.loads(archive.read(name+'/complete.json'))
        src = entry['sources'] if name == 'serial' else entry['sources']['files']
        require(entry['fit'] and src == {p:sha(p) for p in files}
                and [r['seed'] for r in entry['routes']] == LOCK['route_seeds']
                and all(r['mhz'] >= LOCK['common_mhz'] and
                        all(r[k] <= n for k,n in LOCK['cap'].items()) for r in entry['routes']),
                'source or route eligibility')
        key = entry['attempt']+'/obj/Vsystem'
        return dict(path=name+'/'+key, digest=entry['files'][key])

    with ZipFile(primary) as z, ZipFile(serial) as s:
        common = processor(s, 'serial', SOURCES)
        info = {}
        for case in CASES:
            old = json.loads(z.read(f'fork-{case}-0-4-split-00-00/complete.json'))
            mask = old['choice']
            require(mask.bit_count() == 4 and old['stages'][-1]['after'] == mask, 'G4 selection')
            wired = processor(z, f'wired-{mask:02x}', FILES)
            info[case] = dict(mask=mask, wired=wired, serial=common)
        return info


def inputs(case, mask, fw, variant):
    c, _, service, _ = dataset(case)
    require(len(service) == 4 and all(len(s) == 32 for s in service), 'service partitions')
    rows = [r for s in service for r in s]
    ram, end = memory(fw, 0, mask, [[]], [rows], c)
    pack = VARIANTS[variant]
    ram = ram[:0x4814] + struct.pack('<I', pack) + ram[0x4818:]
    expected = struct.pack('<6I10Q128Q', 0,1,128,0,mask,pack,*c,*(x for x,_ in rows))
    require(ram[0x4800:end] == expected and not any(ram[end:]), 'job payload or labels')
    return c, rows, ram, end


def read_word(d, mask, serial):
    e = [oracle.layer(d, j) for j in range(8)]
    score = d.bit_count() + sum(v for j,v in enumerate(e) if mask >> j & 1)
    require(score < 256, 'score overflow')
    return ((score << 24) | sum(e[j] << (6*j) for j in range(4))) if serial else score


def parse(text, modes):
    traces, arm = {}, None
    for line in text.splitlines():
        kind, *fields = line.split()
        nums = tuple(map(int, fields))
        require(len(nums) == {'M':1, 'E':5, 'R':8, 'Z':7}.get(kind)
                and all(0 <= n < 2**32 for n in nums), 'trace shape')
        if kind == 'M':
            require(arm is None and nums[0] not in traces, 'mode')
            arm, = nums
            traces[arm] = []
        else:
            require(arm is not None, 'stray record')
            traces[arm].append((kind, nums))
            if kind == 'Z':
                arm = None
    a,b = map(int,modes)
    require(arm is None and set(traces) == {7,a,b} and list(traces)[0] == 7
            and traces[a] == traces[b], 'checkpoint or duplicate control')
    return traces


def audit(text, fw, kind, mask, centers, rows, predictions, variant):
    serial = kind == 'serial'
    traces = parse(text, MODES[kind])
    (e, boot), (z,(prefix,n,ops,loads,stores,fetch,waits)) = traces[7]
    require(e == 'E' and z == 'Z' and boot == (1,1,prefix-1,n,0) and ops == waits == 0
            and prefix > n > 0 and fetch >= n and stores > 0 and loads+stores+fetch <= prefix,
            'boot')
    trace = traces[int(MODES[kind][0])]
    cursor = custom = used = retired = 0
    last = previous = prefix-1

    def take(key):
        nonlocal cursor
        require(cursor < len(trace) and trace[cursor][0] == key, 'record order')
        cursor += 1
        return trace[cursor-1][1]

    def event(tag, value):
        nonlocal last, previous, retired, used
        k, v, t, r, count = take('E')
        require((k,v,count) == (tag,value,custom) and t > last
                and custom-used+1 <= r-retired <= t-previous, 'event or exposure')
        last = previous = t
        retired, used = r, custom
        return t

    def operation(op, d, want):
        nonlocal custom, last
        start, end, pc, insn, a, b, value, wait = take('R')
        require(start > last and wait == int(serial and op == 0) and end == start+3+wait
                and pc % 4 == 0 and pc+4 <= len(fw) and struct.unpack_from('<I',fw,pc)[0] == insn
                and insn & 0x707f == 43 and insn & 0xf80 and insn >> 25 == op
                and (b << 32 | a) == d and value == want, 'PCPI retirement')
        last = end
        custom += 1
        return pc

    install = 0
    if serial:
        start = event(5, mask)
        operation(2, mask, 0)
        probe = 0x10000ff00 | mask
        for _ in range(3):
            operation(0, probe, read_word(probe, mask, True))
        install = event(9, mask)-start
    event(6, VARIANTS[variant])
    start = event(3, 4)
    before = custom
    sites = None
    for (x,_), y in zip(rows, predictions, strict=True):
        pcs = [operation(0, x^c, read_word(x^c, mask, serial)) for c in centers]
        if sites is None:
            sites = pcs
        require(len(set(pcs)) == 10 and pcs == sites, 'ten unrolled sites')
        event(2, y)
    service = event(8, 4)-start
    event(7, 0)
    cycles, r, count, loads, stores, fetch, waits = take('Z')
    require(cursor == len(trace) and cycles+prefix == last+1 and cycles > r == retired
            and count == custom and custom-before == 1280 and waits == (1283 if serial else 0)
            and loads >= 256 and stores >= 132+2*serial and fetch >= r
            and loads+stores+fetch <= cycles and cycles+prefix+8193 <= LOCK['limit_cycles'],
            'counters or deadline')
    return dict(service=service, install=install, cycles=cycles, prefix=prefix,
                with_load=cycles+prefix+8193, service_ops=custom-before,
                service_waits=waits-3*serial, total_ops=custom, total_waits=waits,
                order=list(traces)[1:], service_pc=sites)


def args(case, kind, end):
    return list(map(str, [1193+CASES.index(case), LOCK['limit_cycles'], end, MODES[kind]]))


def summary(mask, pred, variants):
    tuned = dict(wired=variants['pack4']['wired'], serial=variants['pack24']['serial'])
    row = dict(mask=mask, rows=len(pred), predictions=pred, variants=variants, tuned=tuned)
    for kind in MODES:
        method = min(variants, key=lambda v:(variants[v][kind]['service'], v))
        row[kind] = dict(method=method, **variants[method][kind])
    return row


def run(root, wired_root=Path('runs/edge-v1'), serial_root=Path('runs/edge-complete'),
        primary=PRIMARY, serial=SERIAL):
    info = boards(primary, serial)
    r = Run(root)
    r.call('compiler', *COMPILE, root/'guest.elf', timeout=30)
    r.call('flat', 'python3', '-B', 'tools/flat.py', root/'guest.elf', root/'guest.bin', timeout=15)
    fw = (root/'guest.bin').read_bytes()
    files, results = ['guest.bin', 'events.jsonl'], {}
    for case, setup in info.items():
        mask = setup['mask']
        variants = {}
        for variant in VARIANTS:
            c, rows, ram, end = inputs(case, mask, fw, variant)
            pred = oracle.predictions(rows, c, mask)
            base = case+'-'+variant
            (root/(base+'.bin')).write_bytes(ram)
            files.append(base+'.bin')
            variants[variant] = {}
            for kind in MODES:
                label = base+'-'+kind
                exe = (wired_root if kind == 'wired' else serial_root)/setup[kind]['path']
                require(sha(exe) == setup[kind]['digest'], 'simulator identity')
                log = r.call(label, exe, root/(base+'.bin'), root/(label+'.state'),
                             *args(case, kind, end), timeout=30)
                variants[variant][kind] = audit(log, fw, kind, mask, c, rows, pred, variant)
                files.extend([label+'.out',label+'.state'])
        results[case] = summary(mask, pred, variants)
    save(root/'result.json', dict(tag=TAG, results=results, boards=info,
         sources=sources(primary,serial), files={k:sha(root/k) for k in files}))
    with ZipFile(root/'service.zip', 'x') as z:
        for key in files+['result.json']:
            write(z, key, (root/key).read_bytes())


def review(path, primary=PRIMARY, serial=SERIAL):
    info = boards(primary,serial)
    with ZipFile(path) as z:
        require(len(set(z.namelist())) == len(z.namelist()) and
                sum(i.file_size for i in z.infolist()) < 8*1024**2, 'archive layout')
        report = json.loads(z.read('result.json'))
        files = {k:z.read(k) for k in z.namelist() if k != 'result.json'}
    require(report['tag'] == TAG and report['boards'] == info
            and report['sources'] == sources(primary,serial)
            and report['files'] == {k:digest(v) for k,v in files.items()}, 'service evidence')
    events = [json.loads(row) for row in files['events.jsonl'].splitlines()]
    stages = [c+'-'+v+'-'+k for c in CASES for v in VARIANTS for k in MODES]
    require([e['stage'] for e in events] == ['compiler','flat']+stages
            and all(e['exit'] == 0 and not e.get('timeout') and
                    0 < e['wall_s'] <= e['timeout_s']+1 and e['peak_rss_bytes'] > 0 for e in events),
            'command sequence')
    root = Path(events[0]['command'][-1]).parent
    require(events[0]['command'] == COMPILE+[str(root/'guest.elf')]
            and events[1]['command'] == ['python3','-B','tools/flat.py',str(root/'guest.elf'),
                                         str(root/'guest.bin')], 'firmware command')
    fw = files['guest.bin']
    results = {}
    commands = iter(events[2:])
    for case, setup in info.items():
        mask = setup['mask']
        variants = {}
        for variant in VARIANTS:
            c, rows, ram, end = inputs(case, mask, fw, variant)
            pred = oracle.predictions(rows, c, mask)
            base = case+'-'+variant
            require(ram == files[base+'.bin'], 'RAM')
            variants[variant] = {}
            for kind in MODES:
                label = base+'-'+kind
                ev = next(commands)
                text = files[label+'.out']
                require(ram[:0x7800] in files[label+'.state'] and digest(text) == ev['stdout_sha']
                        and ev['command'][0].endswith('/'+setup[kind]['path'])
                        and ev['command'][1:] == [str(root/(base+'.bin')), str(root/(label+'.state')),
                                                *args(case,kind,end)], 'checkpoint or run')
                variants[variant][kind] = audit(text.decode(), fw, kind, mask, c, rows, pred, variant)
        results[case] = summary(mask, pred, variants)
    require(report['results'] == results, 'summary changed')
    return results


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument('--run', type=Path, help='fresh run folder')
    p.add_argument('--wired-root', type=Path, default=Path('runs/edge-v1'))
    p.add_argument('--serial-root', type=Path, default=Path('runs/edge-complete'))
    p.add_argument('--primary', type=Path, default=PRIMARY)
    p.add_argument('--serial', type=Path, default=SERIAL)
    p.add_argument('archive', type=Path, nargs='?', default=Path('edgepulse/service.zip'))
    a = p.parse_args()
    if a.run:
        run(a.run, a.wired_root, a.serial_root, a.primary, a.serial)
    result = review(a.run/'service.zip' if a.run else a.archive, a.primary, a.serial)
    for case, row in result.items():
        for variant, pair in row['variants'].items():
            print(case, variant, 'wired', pair['wired']['service'], 'serial',
                  pair['serial']['service'], 'serial install', pair['serial']['install'])


if __name__ == '__main__':
    main()
