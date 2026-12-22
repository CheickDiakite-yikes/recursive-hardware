"""Offline evidence for changing a dictionary, from the repository root.

Reprices saved paths and checks small cases. Counts certificate records without
rerunning the large orbit, boundary, policy or circuit searches.
"""
from collections import Counter
from fractions import Fraction
from itertools import combinations
import json
import lzma
from pathlib import Path

from tools.record import require

ROOT = Path(__file__).resolve().parents[1]
SOURCES = {
    'toy': ['bridge/math.json', 'bridge/math_check.py', 'bridge/check.py'],
    'support': ['bridge/PROOF.md', 'bridge/LENGTH.md', 'bridge/math.json'],
    'bar': ['output/pdf/one-slot.pdf', 'bridge/demo.py', 'bridge/cells.zlib',
            'bridge/cover.json', 'bridge/verification.json', 'bridge/readers.json'],
    'seven': ['output/pdf/seven.pdf', 'seven/PROOF.md', 'seven/instance.json',
              'seven/cert.json', 'seven/layer.jsonl.xz', 'seven/check.py', 'seven/upper.py'],
    'eight': ['output/pdf/eighth.pdf', 'eighth/README.md', 'eighth/examples.json',
              'eighth/proof.jsonl.xz', 'eighth/witness.py', 'eighth/check.py'],
    'census': ['eighth/RESULTS.md', 'eighth/summary.json', 'eighth/moves.json',
               'eighth/optima.json', 'eighth/orders.json', 'eighth/ties.json'],
    'turn': ['output/pdf/sixteen.pdf', 'crossing/REVERSAL.md', 'crossing/all_paths.json',
             'crossing/terminal.json', 'crossing/frontier.py', 'crossing/odds.py'],
}


def read(name):
    return json.loads((ROOT/name).read_bytes())


def checked_path(rows, capacity, price, pool, decode=str):
    """A live stamp may enter on the same move that another leaves."""
    steps = []
    for bill,entries in rows:
        box = frozenset(map(decode,entries))
        require(len(entries)==len(box)<=capacity and box<=pool and price(box)==bill,
                'illegal dictionary or wrong press count')
        here = set(entries)
        drop,add = (previous-here,here-previous) if steps else (set(),set())
        require(not steps or max(len(drop),len(add))==1,'illegal move')
        steps.append(dict(cost=bill,box=sorted(here),drop=sorted(drop),add=sorted(add)))
        previous = here
    return steps


def small(words, tours, expected, decode=str):
    from bridge.check import candidates, cost_fn
    block = [decode(w) for w,count in words for _ in range(count)]
    pool = set(candidates(block))
    price = cost_fn(block)
    slots = len(tours[0][0][1])
    direct,spare = [checked_path(path,slots+i,price,pool,decode) for i,path in enumerate(tours)]
    require(direct[0]==spare[0] and direct[-1]['box']==spare[-1]['box'],'different goals')
    require([[s['cost'] for s in row] for row in (direct,spare)]==expected,'path prices')
    return dict(words=words,slots=slots,direct=direct,spare=spare,start=expected[0][0],
                end=expected[0][-1],peak=max(expected[0]),stamps=len(pool))


def examples():
    from bridge.check import candidates, cost_fn
    from bridge.demo import payload
    from bridge.math_check import cubic, support
    data = read('bridge/math.json')
    doc = data['four']
    words = doc['rows']
    start = frozenset(doc['private'])
    price = cost_fn([w for w,n in words.items() for _ in range(n)])
    buckets = [[],[],[]]
    for pair in combinations(candidates(words),2):
        buckets[len(start-set(pair))].append(price(frozenset(pair)))
    minima = [min(b) for b in buckets]
    require(minima==[54,55,48]==[x['presses'] for x in doc['by_swaps']] and
            list(map(len,buckets))==[1,32,120] and support(words)==2,'two-slot census')
    goal = ['ABC','FGH']
    direct = [[54,sorted(start)],[55,['ABCE','FGH']],[48,goal]]
    spare = [direct[0],[34,sorted(start|{'FGH'})],[41,['ABCE',*goal]],[48,goal]]
    toy = small([list(x) for x in words.items()],[direct,spare],[[54,55,48],[54,34,41,48]])
    toy.update(boxes=sum(map(len,buckets)),by_distance=minima)
    require(toy['boxes']==doc['boxes']==153,'toy boxes')

    # One finite check of the construction. The existence proof needs growing alphabets.
    graph = data['graphs'][0]
    require(cubic(graph['n'],graph['edges'])==graph and graph['max_gain_by_x']==[0,-7,-10,-10,1],
            'support-three check')
    require(18**144 < 2**45*17**136 and 322**32<2*321**32 and 642<2**10,'bisection bound')
    n = 320
    threshold = dict(two=2,three='unbounded',even_n_min=n,k=9*n//2,loss_at_least=3*((n+11)//12)-2,
                     gain=1,small_graph=graph,
                     scope='Four-letter words, positive weights, start with the heaviest whole words. '
                           'Support counts distinct words containing a pair. Radius counts missing '
                           'originals at a cheaper endpoint. For even n ≥ 320 some instances with '
                           '9n/2 slots require full replacement and a loss of at least 3 ceil(n/12) − 2.')

    # The demo re-enumerates the actual 32-word block and all four-entry boxes.
    d = payload()
    bar = small(d['words'],d['tours'],[[62,65,60],[62,50,55,60]],bytes.fromhex)
    name,index,cert = read('bridge/cover.json')['01234']['32']
    frames = read('bridge/readers.json')
    bits, = [row[-1] for row in frames['cases'] if row[:4]==[name,'primary',32,index]]
    require((name,index)==('bar',13) and bits==[695,623,668,677] and
            d['reachable']==[[7,62],[7,62],[7,62],[91,60]] and
            cert['check']['total']==31465 and cert['check']['peak']==bar['peak'],'barrier')
    ticks = {k:v['bits']+v['frames'] for k,v in frames['plans'].items() if k in ('direct','staged')}
    require(ticks==dict(direct=61527,staged=192054) and frames['plans']['direct']['frames']==37,
            'reader ledger')
    bar.update(boxes=31465,block=index,frame_bits=bits,reachable=d['reachable'],
               limits=[62,63,64,65],simulated_ticks_37_cases=ticks)
    return toy,bar,threshold


def thresholds():
    from bridge.check import candidates, cost_fn
    from eighth.witness import expand
    a = read('seven/instance.json')
    b = read('eighth/examples.json')[-1]
    certs = read('seven/cert.json')
    routes = [[[cost,box.split()] for cost,box in row['path']] for row in certs]
    paths = []
    for row in b['paths']:
        box = set(b['old'])
        boxes = [sorted(box)]
        for move in row['steps'].split():
            drop,add = map(expand,move.split('/'))
            if drop:
                box.remove(drop)
            if add:
                box.add(add)
            boxes.append(sorted(box))
        paths.append(list(zip(row['bills'],boxes,strict=True)))
    out = []
    for n,words,old,goal,rows,peaks,cert in (
        (7,a['old']|a['other'],a['old'],a['destination'],routes,[2227,2083,2082],'seven/layer.jsonl.xz'),
        (8,b['words'],b['old'],b['target'],paths,[942,858,852],'eighth/proof.jsonl.xz')):
        price = cost_fn([w for w,m in words.items() for _ in range(m)])
        pool = set(candidates(words))
        bills = []
        for spare,row in enumerate(rows):
            checked_path(row,n+spare,price,pool)
            require(set(row[0][1])==set(old) and set(row[-1][1])==set(goal),'endpoint drift')
            bills.append([cost for cost,_ in row])
        require(list(map(max,bills))==peaks and not set(old)&set(goal),'threshold witnesses')
        # Only the chosen final printing of outgoing words matters here.
        pairs = Counter(tuple(sorted([w[:2],w[2:]])) for w in old)
        require(all(x!=y and {x,y}<=set(goal) for x,y in pairs) and
                max(pairs.values())==9-n,'unordered piece multiplicity')
        with lzma.open(ROOT/cert) as f:
            classes = Counter(len(json.loads(line)[0]) for line in f)
        require(classes==({3:13,4:48,5:173,6:665} if n==7 else {7:1143}),'certificate size')
        restricted = ('Repeated unordered pairs of different arriving stamps are allowed.' if n==7 else
                      'One optimal final printing must use each unordered pair of distinct arriving '
                      'stamps on at most one outgoing word.')
        out.append(dict(first=n,through=n-1,start=bills[0][0],end=bills[0][-1],
                        peaks=peaks,bills=bills,classes=classes[n-1],max_pair_uses=max(pairs.values()),
                        scope='Choose a no-costlier destination from a whole-word start. '
                              'Peaks use zero, one and two extra slots, returned at the end. '+restricted))
    require([r['closed']['boundary'] for r in certs[:2]]==out[0]['peaks'][:2] and
            [r['peak'] for r in b['paths']]==out[1]['peaks'],'archived peaks')
    require([(d['start'],d['end']) for d in out]==[(2082,2081),(852,846)],'endpoint costs')
    return out


def census():
    def totals(file):
        counts = Counter()
        for key,group in read('eighth/'+file+'.json').items():
            parts = [Counter(v) for k,v in group.items() if k!='total']
            require(len(parts)==(20 if key.startswith('32/') else 19) and
                    sum(parts,Counter())==group['total'],'circuit subtotal')
            counts.update(group['total'])
        return counts
    first,best = totals('summary'),totals('optima')
    moves = read('eighth/moves.json')['rows']
    orders = read('eighth/orders.json')['paths']
    ties = read('eighth/ties.json')
    radius = [first[f'r{i}'] for i in (1,2,3)]
    require(first['blocks']==best['cases']==ties['cases']==12616 and
            radius==[2642,265,41] and sum(radius)==sum(row[-1] for row in moves)==2948 and
            first['one']==sum(row[-1] for row in moves if row[1])==16,'first gain')
    counts = [sum(row[-1] for row in moves if row[i]==4) for i in (2,3)]
    require(counts==[8,6] and best['7']+best['8']==best['path0']==len(orders)==30 and
            all(x['strict']>0 for x in orders),'safe moves or distant optima')
    adverse, = [x for x in orders if x['safe']<x['total']]
    require(Fraction(adverse['safe'],adverse['total'])==Fraction(61,70),'order sensitivity')
    return dict(cases=first['blocks'],improvable=sum(radius),radius=radius,need_spare=first['one'],
                four_moves=counts[0],four_with_spare=counts[1],distant_optima=len(orders),
                optimum_distance=[best[str(i)] for i in range(9)],unsafe_order_fraction='9/70',
                scope='Overlapping EPFL block and capacity cases on 20 circuits. Distances from the '
                      'byte-order start. Four-move counts end at any saving with spare returned. '
                      'All 30 distant optima have a strictly descending route without a spare.')


def turn():
    from crossing.frontier import check
    from crossing.odds import hull, line
    data = read('crossing/all_paths.json')
    rows = data['graph']['choices']
    pieces = hull(rows)
    require(pieces==[{k:r[k] for k in ('after','position')} for r in data['active']],'policy envelope')
    p = Fraction(121,200)
    value = min(line(r,p) for r in rows)
    chosen, = [r for r in rows if line(r,p)==value]
    check(4,[dict(chosen)])
    gap = min(line(r,p) for r in data['restricted'])-value
    interval = [pieces[i]['after'] for i in (5,7)]
    require(interval==['363/601','38/55'] and chosen['endings']==[[14,13,247,250]] and
            chosen['cost']==[9532,26232] and gap==p,'turn at batch 16')
    terminal = read('crossing/terminal.json')
    require(terminal['free']['active'][5]['endings']==chosen['endings'] and
            all(t[1]>=t[0] for r in terminal['stop']['active'] for t in r['endings']),
            'terminal condition controls')
    active = [dict(after=x['after'],cost=rows[x['position']]['cost'],
                   endings=rows[x['position']]['endings']) for x in pieces]
    require(active[6]['endings']==[[15,14,241,247]] and value==Fraction(39271,2),'second regime')
    return dict(p=float(p),interval=interval,before=247,after=250,trade=1,missing=[14,13],
                short=chosen['cost'][0],long=chosen['cost'][1],gap=float(gap),
                expected=float(value),active=active,
                scope='Open probability interval. At 60.5% the gap compares the optimum to the best '
                      'policy that never increases the number of originals held before the fork. '
                      'The return survives removing the final-box rule and disappears when the old '
                      'work never returns.')


def collect():
    require(all((ROOT/f).is_file() for group in SOURCES.values() for f in group),'missing source')
    toy,bar,support = examples()
    seven,eight = thresholds()
    return dict(toy=toy,bar=bar,support=support,seven=seven,eight=eight,census=census(),
                turn=turn(),sources=SOURCES)


if __name__=='__main__':
    print(json.dumps(collect(),indent=2))
