"""Three counterfactuals for the self-mining pilot. See bootstrap/CONTROLS.md."""
from itertools import combinations
import json
from pathlib import Path
import sys

from bootstrap.experiment import Run, compile_guest, build, fork, require, save
from bootstrap.isa import unit, rewrite, oracle, validate


def disjoint(sites):
    order = sorted(divmod(s, 256) for s in sites)
    return all(i+n <= j for (i,n),(j,_) in zip(order, order[1:]))


def flat(code, counts, k):
    scores = dict(oracle(code, counts, 0))
    sets = [(sum(scores[s] for s in sites), sites)
            for sites in combinations(scores, k) if disjoint(sites)]
    best = max(score for score,_ in sets)
    top = [sites for score,sites in sets if score == best]
    # Label units in order of selection by original score, including ties.
    ordered = sorted(min(top), key=lambda s: (-scores[s], s))
    return dict(total=len(sets), ties=len(top), score=best, sites=ordered,
                code=rewrite(code, ordered, 0), units=[unit(code,s) for s in ordered])


def reuse(code, units):
    """Match the same register-normalized expression, sharing one hardware ID."""
    selected = {}
    expressions = [u['expr'] for u in units]
    for site,_ in oracle(code, [1]*len(code), 0):
        expr = unit(code,site)['expr']
        if expr in expressions and disjoint([*selected,site]):
            selected[site] = expressions.index(expr)
    program = rewrite(code, list(selected), 0)
    for i,w in enumerate(program):
        if w&127 == 43:
            index = list(selected.values())[w >> 25]
            program[i] = (w & 0x1ffffff) | (index << 25)
    validate(program, len(units))
    return program, list(selected.items())


def advance(mapping, site):
    pos, size = divmod(site, 256)
    return mapping[:pos+1] + mapping[pos+size:]


def virtual(root, opt, depth=3):
    # Deliberately has no reference to any recorded staged results.
    r = Run(root)
    base = compile_guest(r, opt)
    exe = build(r, [])
    mapping = list(range(len(base)))
    target_code = base
    records = []
    for g in range(depth+1):
        # IDs exist only in the data being parsed. A missing expression
        # deliberately fails if the base processor ever executes one.
        descriptors = [None] * g
        p = fork(Run(r.d/f'p{g}'), exe, descriptors, [base,base], target_code, [1]*len(target_code))
        arm = p['arms']['0']
        counts = [arm['profile'][j] for j in mapping]
        search = fork(Run(r.d/f's{g}'), exe, descriptors, [base,base], target_code, counts)
        chosen = search['arms']['0']['emitted']
        records.append(dict(code=target_code, mapping=mapping, counts=counts, site=chosen,
                            candidates=search['candidates'], profiling=arm['cycles'],
                            search=search['arms']['0']['cycles']))
        save(r.d/'virtual.json', records)
        if not chosen or g == depth:
            break
        target_code = rewrite(target_code, [chosen], g)
        mapping = advance(mapping, chosen)
    return records


def compare(src, root, opt='-O3'):
    virtuals = virtual(root/'shadow', opt)
    stages = json.loads((src/'done.json').read_text())['stages']
    initial = stages[0]
    results = []
    for g, (v,stage) in enumerate(zip(virtuals, stages)):
        r = src/f'g{g}'/stage['attempt']
        real = stage['search']
        matches = dict(code=v['code']==stage['code'], counts=v['counts']==stage['counts'],
                       candidates=v['candidates']==real['candidates'],
                       choice=v['site']==real['arms']['1']['emitted'])
        profile = json.loads((r/'profile/fork.json').read_text())['arms']['1']
        row = dict(g=g, matches=matches, real_profile=profile['cycles'],
                   real_search=real['arms']['1']['cycles'], virtual_profile=v['profiling'],
                   virtual_search=v['search'])
        if g:
            best = flat(initial['code'], initial['counts'], g)
            row['flat'] = best
            row['flat_binary_matches'] = best['code'] == stage['code']
            row['flat_exprs_match'] = ([u['expr'] for u in best['units']] ==
                                       [u['expr'] for u in stage['units']])
            if row['flat_exprs_match']:
                program, sites = reuse(initial['code'], best['units'])
                row['reuse'] = dict(code=program, sites=sites)
                paired = fork(Run(root/f'reuse{g}'), r/'obj/Vsystem', stage['units'],
                              [stage['code'], program], stage['code'], stage['counts'])
                row['reuse']['fork'] = paired
                require(paired['arms']['0'] == real['arms']['1'], 'different staging')
        results.append(row)
        save(root/'controls.json', results)
        print(g, matches, row.get('flat_binary_matches'), row.get('flat_exprs_match'), flush=True)
    require(len(results) == len(stages), 'short shadow')
    print('Width 7', len(oracle(initial['code'],initial['counts'],0,7)))


if __name__ == '__main__':
    compare(Path(sys.argv[1]), Path(sys.argv[2]), *sys.argv[3:])
