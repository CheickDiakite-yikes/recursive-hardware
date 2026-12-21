"""Run a certified one-pass counterfactual on the original simulated CPU."""
import json
from pathlib import Path
import sys

from .self_controls import flat
from bootstrap.experiment import Run, read_guest, require, save, sha
from bootstrap.isa import image, oracle, rewrite


def source():
    s = Path('bootstrap/miner.c').read_text()
    s = s.replace('U best = 0, winner = 0;', '''U first = 0, second = 0, third = 0;
    U hi = 0, mid = 0, lo = 0;''')
    s = s.replace('if (score > best) { best = score; winner = site; }', '''
            if (score > hi) {
                lo = mid; third = second;
                mid = hi; second = first;
                hi = score; first = site;
            } else if (score > mid) {
                lo = mid; third = second;
                mid = score; second = site;
            } else if (score > lo) {
                lo = score; third = site;
            }''')
    s = s.replace('io[7] = winner;', '''
    #define APART(x,y) (((x>>8)+(x&255) <= (y>>8)) || ((y>>8)+(y&255) <= (x>>8)))
    if (!third || !APART(first,second) || !APART(first,third) || !APART(second,third)) {
        io[7] = 0;
        for (;;) {}
    }
    io[3] = first;
    io[4] = second;
    io[7] = third;''')
    return s


def run(src, out):
    stages = json.loads((src/'done.json').read_text())['stages']
    original = stages[0]
    g0 = src/'g0'/original['attempt']
    r = Run(out)
    c = r.d/'static.c'
    c.write_text(source())
    cmd = json.loads((g0/'events.jsonl').read_text().splitlines()[0])['command']
    require(cmd[-3] == 'bootstrap/miner.c' and cmd[0:2] == ['zig','cc'], 'toolchain')
    r.call('compile', *cmd[:-3], c, '-o', r.d/'static.elf')
    r.call('extract', 'python3', '-B', 'tools/flat.py', r.d/'static.elf', r.d/'static.bin')
    fixed = read_guest((r.d/'static.bin').read_bytes())
    base = original['code']
    counts = original['counts']
    im = r.d/'image.bin'
    im.write_bytes(image([base,fixed], base, counts))
    exe = g0/'obj/Vsystem'
    ck = r.d/'checkpoint'
    r.call('boot', exe, ck, -1, 0, im)
    digest = sha(ck)
    inputs = oracle(base, counts, 0)
    best = flat(base, counts, 3)
    require(best['code'] == stages[3]['code'], 'different solution')
    timing = []
    for mode in (0,1):
        ops = r.d/f'ops{mode}.bin'
        log = r.call(f'arm{mode}', exe, ck, mode, 5000000, ops)
        events = [list(map(int,line.split()[1:])) for line in log.splitlines() if line.startswith('E ')]
        trace = [(2,0)] + [(i,v) for row in inputs for i,v in zip((3,4),row)]
        trace += list(zip((3,4,7),best['sites'])) if mode else [(7,best['sites'][0])]
        require([(e,v) for e,v,*_ in events] == trace, 'unverified static choice')
        require(not ops.stat().st_size and sha(ck) == digest, 'unexpected hardware or checkpoint')
        timing.append(events[-1][2])
    require(timing[0] == original['search']['arms']['0']['cycles'], 'unmatched control')
    profile = json.loads((g0/'profile/fork.json').read_text())['arms']['1']['cycles']
    result = dict(checkpoint=digest, sites=best['sites'], profile=profile, original=timing[0],
                  selection=timing[1], total=profile+timing[1])
    save(r.d/'static.json', result)
    print(result)


if __name__ == '__main__':
    run(Path(sys.argv[1]), Path(sys.argv[2]))
