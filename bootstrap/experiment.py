"""Reproducible feedback pilot. One Verilated system per physical configuration."""
import json
import struct
import sys
from pathlib import Path
from .isa import BASES, image, read_guest, oracle, winner, rewrite, unit
from .units import evaluate, prove
from tools.record import Run, require, save, sha
sys.path.insert(0, 'tools')
from hardware import route

LIMITS = dict(TRELLIS_COMB=2400, TRELLIS_FF=650, DP16KD=16, MULT18X18D=0, ALU54B=0)


def compile_guest(r, opt):
    args = ['zig', 'cc', '-target', 'riscv32-freestanding', '-mcpu=generic_rv32',
            '-mabi=ilp32', '-ffreestanding', '-nostdlib', '-fno-stack-protector',
            '-fno-unroll-loops', opt, '-mno-relax', '-fomit-frame-pointer',
            '-g0', '-fno-jump-tables']
    r.call('compile', *args, '-Wl,-T,src/link.ld', 'src/start.S', 'bootstrap/miner.c',
           '-o', r.d/'guest.elf')
    r.call('extract', 'python3', '-B', 'tools/flat.py', r.d/'guest.elf', r.d/'guest.bin')
    return read_guest((r.d/'guest.bin').read_bytes())


def build(r, units):
    prove(r, units)
    if units:
        prove(r, units, True)
    obj = r.d/'obj'
    r.call('build', 'verilator', '--cc', '--exe', '--build', '--savable', '-j', '1',
           '-DRISCV_FORMAL', '-Wno-fatal', '--top-module', 'system', '--Mdir', obj,
           'rtl/system.v', r.d/'extension.v', 'vendor/picorv32.v', 'bootstrap/sim.cpp', timeout=180)
    return obj/'Vsystem'


def parse(log, ops, base, path, units, expect):
    events, counts = [], {}
    for line in log.splitlines():
        kind, *fields = line.split()
        nums = list(map(int, fields))
        if kind == 'E':
            events.append(nums)
        elif kind == 'P':
            counts[nums[0]] = nums[1]
        else:
            require(kind == 'M', 'monitor')
            cycles, start, stop, ret, acc, custom, reads, writes, fetch, waits = nums
    want = [(2, 0)] + [(i, v) for row in expect for i, v in zip((3,4), row)] + [(7, winner(expect))]
    require([(e, v) for e, v, *_ in events] == want, 'guest disagrees with independent oracle')
    require(sum(counts.values()) == ret and stop-start == cycles == events[-1][2], 'measurement')
    profile = [counts.get(base+4*i, 0) for i in range(len(path))]
    hits = [0]*len(units)
    for issue, retire, pc, op, a, b, z in struct.iter_unpack('<7I', ops):
        idx = op >> 25
        require(0 <= pc-base < len(path)*4 and path[(pc-base)//4] == op, 'patch site')
        require(evaluate(units[idx]['expr'], a, b, units) == z and issue < retire < cycles,
                'wrong hardware output')
        hits[idx] += 1
    require(acc == custom == sum(hits) == sum(n for n,w in zip(profile,path) if w&127 == 43),
            'unattributed hardware')
    return dict(cycles=cycles, retired=ret, hits=hits, profile=profile, reads=reads,
                writes=writes, fetch=fetch, stalls=waits, emitted=events[-1][1])


def fork(r, exe, units, paths, data, counts):
    expect = oracle(data, counts, len(units))
    im = r.d/'image.bin'
    im.write_bytes(image(paths, data, counts))
    state = r.d/'state.tmp'
    msg = r.call('boot', exe, state, -1, 0, im)
    require(msg.startswith('S ') and state.stat().st_size > 32768, 'checkpoint')
    checkpoint = r.d/'state'
    state.replace(checkpoint)
    arms = {}
    digest = sha(checkpoint)
    for mode in reversed(range(len(paths))):
        ops = r.d/f'ops{mode}.bin'
        log = r.call(f'arm{mode}', exe, checkpoint, mode, 5000000, ops)
        arms[str(mode)] = parse(log, ops.read_bytes(), BASES[mode], paths[mode], units, expect)
        require(sha(checkpoint) == digest, 'state mutation')
    result = dict(image=sha(im), checkpoint=digest, arms=arms, candidates=expect)
    save(r.d/'fork.json', result)
    print(r.d, [(k,v['cycles'],v['hits'],v['emitted']) for k,v in sorted(arms.items())], flush=True)
    return result


def source_hashes():
    paths = [*Path('bootstrap').glob('*.py'), *Path('bootstrap').glob('*.c*'),
             *(Path(s) for s in ('src/link.ld', 'src/start.S', 'tools/flat.py', 'tools/hardware.py',
                                'tools/record.py', 'rtl/system.v', 'vendor/picorv32.v'))]
    return {str(p):sha(p) for p in paths}


def fit(rows):
    return bool(rows) and all(r['mhz'] >= 25 and all(r[k] <= cap for k,cap in LIMITS.items())
                              for r in rows)


def run(root, opt='-O3', routing=True):
    root = Path(root)
    root.mkdir(exist_ok=True, parents=True)
    provenance = dict(opt=opt, routing=routing, inputs=source_hashes())
    checkpoint = root/'done.json'
    if checkpoint.exists():
        result = json.loads(checkpoint.read_text())
        require(result['config'] == provenance, 'source changed')
        return result
    codes, units, stages = [], [], []
    for g in range(4):
        stage = root/f'g{g}'
        stage.mkdir(exist_ok=True)
        stamp = stage/'complete.json'
        if stamp.exists():
            record = json.loads(stamp.read_text())
            require(record['config'] == provenance and record['units'] == units, 'changed experiment')
            for f, digest in record['files'].items():
                require(sha(stage/f) == digest, 'changed artifact')
            code = record['code']
        else:
            r = Run(stage/f'try{len(list(stage.glob("try*")))}')
            code = compile_guest(r, opt) if not g else rewrite(codes[-1], [units[-1]['site']], g-1)
            exe = build(r, units)
            # Collect the new miner's dynamic PC frequencies on its own current code.
            profile = fork(Run(r.d/'profile'), exe, units, [code, code], code, [1]*len(code))
            counts = profile['arms']['1']['profile']
            require(profile['arms']['0'] == profile['arms']['1'], 'sham mismatch')
            test = fork(Run(r.d/'search'), exe, units, [codes[0] if g else code, code], code, counts)
            slow, fast = (test['arms'][str(i)] for i in (0,1))
            require(not any(slow['hits']) and all(fast['hits']), 'dead unit or leaked acceleration')
            inc = None
            if g >= 2:
                inc = fork(Run(r.d/'marginal'), exe, units, [codes[-1], code], code, counts)
                require(inc['arms']['1'] == fast and not inc['arms']['0']['hits'][-1], 'marginal')
            site = fast['emitted']
            choice = unit(code, site) if site else None
            print('Next site', choice, flush=True)
            rows = route(r, [7, 19, 41]) if routing else []
            keep = [p for p in r.d.rglob('*') if p.is_file() and 'obj' not in p.parts]
            record = dict(config=provenance, units=list(units), code=code, counts=counts, choice=choice,
                          search=test, marginal=inc, routes=rows, fits=fit(rows), attempt=r.d.name,
                          files={str(p.relative_to(stage)):sha(p) for p in keep})
            save(stamp, record)
            print('Whole core', [(e['TRELLIS_COMB'], e['mhz']) for e in rows], flush=True)
        codes.append(code)
        stages.append(record)
        if not record['choice'] or (routing and not record['fits']):
            break
        units.append(record['choice'])
    result = dict(config=provenance, stages=stages)
    save(checkpoint, result)
    return result


if __name__ == '__main__':
    run(sys.argv[1], sys.argv[2] if len(sys.argv)>2 else '-O3')
