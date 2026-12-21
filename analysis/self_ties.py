"""Census of exactly tied, disjoint triples from the exploratory -O3 run."""
import json
import sys
from itertools import combinations
from pathlib import Path
from .self_controls import disjoint, reuse
from bootstrap.experiment import Run, unit, build, fit, route, fork, save, require, sha


def census(src, out):
    stages = json.loads((src/'done.json').read_text())['stages']
    initial = stages[0]
    scores = initial['search']['candidates']
    high = max(v for k,v in scores)
    tied = [s for s,v in scores if v == high]
    require(len(tied) == 6 and disjoint(tied), 'pilot-specific tie set')
    rows = []
    for group in combinations(range(len(tied)),3):
        key = ''.join(str(i) for i in group)
        folder = out/key
        folder.mkdir(parents=True, exist_ok=True)
        stamp = folder/'complete.json'
        if stamp.exists():
            row = json.loads(stamp.read_text())
            require(row['source'] == sha(src/'done.json'), 'changed lineage')
            for p,digest in row['files'].items():
                require(sha(folder/p) == digest, 'changed record')
        else:
            r = Run(folder/f'try{len(list(folder.glob("try*")))}')
            units = [unit(initial['code'], tied[i]) for i in group]
            exe = build(r, units)
            rows3 = route(r, [7,19,41])
            row = dict(source=sha(src/'done.json'), key=key, units=units,
                       routes=rows3, fits=fit(rows3), task={}, attempt=r.d.name)
            if row['fits']:
                program, sites = reuse(initial['code'], units)
                row.update(program=program, sites=sites)
                for g in (0,3):
                    stage = stages[g]
                    test = fork(Run(r.d/f'test{g}'), exe, units, [initial['code'],program],
                                stage['code'], stage['counts'])
                    require(test['candidates'] == stage['search']['candidates'], 'changed work')
                    require(all(test['arms']['1']['hits']), 'dead unit')
                    row['task'][str(g)] = test
            row['files'] = {str(p.relative_to(folder)):sha(p) for p in r.d.rglob('*')
                            if p.is_file() and 'obj' not in p.parts}
            save(stamp,row)
        rows.append(row)
        print(key, row['fits'], row['routes'][0]['TRELLIS_COMB'], flush=True)
    save(out/'census.json', rows)


if __name__ == '__main__':
    census(Path(sys.argv[1]), Path(sys.argv[2]))
