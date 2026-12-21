"""One exact selector, its own profile, and paired forks. See PROTOCOL.md."""
import itertools, json, struct, sys, zipfile
from collections import defaultdict, Counter
from pathlib import Path

from bootstrap.isa import read_guest, oracle, unit
from frontier.study import hw
from shared.chip import execute, triple, keys, WORDS
from shared.export import ARCHIVE
from shared.feedback import patch, check_hits
from shared.loop import packed
from shared.feedback import unroll
from shared.solver import vocabulary, value
from shared.stage import stage
from tools.record import Run, save, require, sha


def compile_one(r, test, log, file='turning/guest.c'):
    r.call('compile', 'zig', 'cc', '-target', 'riscv32-freestanding',
           '-mcpu=generic_rv32', '-mabi=ilp32', '-ffreestanding', '-nostdlib',
           '-fno-stack-protector', '-fno-unroll-loops', '-O3', '-mno-relax',
           '-fomit-frame-pointer', '-g0', '-fno-jump-tables', f'-DTEST={test}',
           f'-DLOG={log}', '-Wl,-T,src/link.ld', 'src/start.S', file,
           '-o', r.d/'guest.elf')
    r.call('extract','python3','-B','tools/flat.py',r.d/'guest.elf',r.d/'guest.bin')
    return read_guest((r.d/'guest.bin').read_bytes())


def reference(words):
    types = vocabulary(words, 'flat')
    choices = list(itertools.combinations(types, 3))
    scores = [value(words, set(z)) for z in choices]
    best = max(scores)
    ties = [i+1 for i,x in enumerate(scores) if x == best]
    single = [value(words, {t}) for t in types]
    bound = sum(sorted(single, reverse=True)[:3])
    require(best <= bound, 'bound violated')
    plan = choices[ties[0]-1]
    out, last = [], 0
    for j, t in enumerate(plan):
        score = value(words, set(plan[:j+1]))
        out.extend([[3, triple(t) | ((len(t) == 3) << 30)], [4, score-last]])
        last = score
    return dict(ordered=scores, best=best, ties=ties, single=single, bound=bound,
                stop=ties[0] if best == bound else len(scores),
                plan=plan, tail=out+[[7,best]])


def compare(r, exe, paths, units, words, trace=(None,None)):
    want = reference(words)
    rec = execute(r, exe, paths, *packed(words), limit=40000000)
    a,b = rec['arms']
    for i, arm in enumerate([a,b]):
        check_hits(r,i,paths[i],units,arm)
        scores = want['ordered'][:trace[i]] if trace[i] else []
        require(arm['events'] == [[2,0]] + [[4,s] for s in scores] + want['tail'], 'trace')
    require(a['events'][-7:] == b['events'][-7:], 'decision')
    print(r.d.name, [u['cycles'] for u in [a,b]], [u['hits'] for u in [a,b]], flush=True)
    return rec


def original():
    require(sha(ARCHIVE)==ARCHIVE.with_suffix('.sha256').read_text().split()[0], 'archive')
    with zipfile.ZipFile(ARCHIVE) as z:
        data=json.loads(z.read('closed/parent/complete.json'))
        words={tuple(t):n for t,n in data['next']['words']}
        want=reference(words)
        for i in [0,1]:
            raw=z.read(f'closed/parent/try0/search/arm{i}.out').decode()
            events=[list(map(int,l.split()[1:])) for l in raw.splitlines() if l.startswith('E ')]
            require([e[:2] for e in events[1:]]==[[4,x] for x in want['ordered']]+want['tail'], 'archive')
        require(want['ties']==[4,31] and want['bound']==3392,'fourth')
        return data['units'],words


def pilot(r):
    units,words=original()
    other={(1,2,3):20,(4,5,6):1,(4,5,7):1}
    require(reference(other)['best'] < reference(other)['bound'],'negative control')
    codes={f'{a}{b}':compile_one(Run(r.d/f'c{a}{b}'),a,b) for a,b in itertools.product(range(2),repeat=2)}
    scan=compile_one(Run(r.d/'scan'),0,0,'turning/scan.c')
    from bootstrap.experiment import build
    exe=build(r, units)
    rows={}
    for label,ws in [('old',words),('overlap',other)]:
        ref=reference(ws)
        for log in [1,0]:
            trace=(len(ref['ordered']),ref['stop']) if log else (None,None)
            name=label+str(log)
            rows[name]=compare(Run(r.d/name),exe,[codes['0'+str(log)],codes['1'+str(log)]],units,ws,trace)
            require(all(not a['custom'] for a in rows[name]['arms']),'software')
    return dict(rows=rows, codes=codes, scan=scan)


def run(root):
    root=Path(root)
    src={**keys(),**{f:sha(f) for f in ('turning/guest.c','turning/study.py','turning/scan.c','shared/stage.py',
        'shared/chip.py','shared/feedback.py','shared/loop.py','shared/migration.py','shared/evidence.zip')}}
    p=stage(root,'pilot',pilot,src)
    if '--pilot' in sys.argv:return
    lineage(root,p,src)

def disjoint(words):
    seen=set()
    for w in words:
        pairs={w[:2],w[-2:]}
        if seen & pairs:return False
        seen.update(pairs)
    return True


def sample(r,paths,units,scan):
    exe,rec=hw(r,units)
    if not rec['eligible']:return rec
    depth=len(units)
    current=paths[-1]
    previous=paths[-2] if depth else current
    for name,ws in [('strict',WORDS), ('mirror',{w[::-1]:n for w,n in WORDS.items()})]:
        rec[name]=compare(Run(r.d/name),exe,[previous,current],units,ws)
        if depth:
            a,b=rec[name]['arms']
            delta=b['hits'][-1]*(len(units[-1]['words'])-1)
            require(a['hits']==b['hits'][:-1]+[0] and a['retired']-b['retired']==delta,
                    'deployment attribution')
    if depth==3:
        rec['total']=compare(Run(r.d/'total'),exe,[paths[0],current],units,WORDS)
        return rec
    profile=rec['strict']['arms'][1]['profile']
    words,types=unroll(current,profile,depth)
    require(3<=len(types) and len(words)<=15,'extraction domain')
    rec['words']=list(words.items())
    rec['types']=list(types.items())
    rec['search']=compare(Run(r.d/'search'),exe,[previous,current],units,words)
    if depth:
        a,b=rec['search']['arms']
        require(a['hits'][:-1]==b['hits'][:-1] and not a['hits'][-1],'switch')
        delta=b['hits'][-1]*(len(units[-1]['words'])-1)
        require(a['retired']-b['retired']==delta,'search attribution')
        rec['total']=compare(Run(r.d/'total'),exe,[paths[0],current],units,words)
    if disjoint(words) and len(words)>=3:
        rec['direct']=compare(Run(r.d/'direct'),exe,[paths[0],scan],units,words)
    events=rec['search']['arms'][1]['events']
    ids={triple(t) | ((len(t)==3)<<30):t for t in types}
    plan=[ids[key] for channel,key in events if channel==3]
    rec['ranked']=sorted(plan,key=lambda t:-value(words,{t}))
    group=types[rec['ranked'][0]]
    rec['chosen']=group
    rec['next']=patch(current,group,depth)
    return rec


def lineage(root,p,src):
    paths=[p['codes']['10']]
    units=[]
    rows=[]
    for i in range(4):
        src={**src,'input':sha(root/(f'g{i-1}' if i else 'pilot')/'complete.json')}
        g=stage(root,'g'+str(i),lambda r:sample(r,paths,units,p['scan']),src)
        rows.append(g)
        if not g['eligible'] or i==3:break
        print('install',g['chosen'][0]['expr'],flush=True)
        paths.append(g['next'])
        units.append(g['chosen'][0])
    # Reconstruct the one-shot mapping independently in original PC coordinates.
    # Three disjoint winning types here. No re-extraction or new search allowed.
    if len(rows)==4 and rows[-1]['eligible']:
        zero=rows[0]
        table={tuple(t):sites for t,sites in zero['types']}
        groups=[table[tuple(t)] for t in zero['ranked']]
        from bootstrap.isa import rd, target, move, validate
        code=paths[0]
        keep={}
        removed=set()
        for idx,group in enumerate(groups):
            for u in group:
                j,n=divmod(u['site'],256)
                require(not (set(range(j,j+n))&(removed|set(keep))), 'fixed plan overlap')
                x,y=u['regs']
                keep[j]=(idx<<25)|(y<<20)|(x<<15)|(rd(code[j])<<7)|43
                removed.update(range(j+1,j+n))
        pc={j:k for k,j in enumerate(i for i in range(len(code)) if i not in removed)}
        fixed=[]
        for j in pc:
            w=keep.get(j,code[j])
            addr=target(j,w)
            fixed.append(w if addr is None else move(w,pc[addr]-pc[j]))
        validate(fixed,3)
        identical=(fixed==paths[-1] and [g[0]['expr'] for g in groups]==[u['expr'] for u in units])
        print('fixed same',identical,flush=True)
        save(root/'fixed.json',dict(identical=identical,code=fixed,units=[g[0] for g in groups]))
        require(identical,'different fixed map, run separate comparison')


if __name__=='__main__':run(sys.argv[1])
