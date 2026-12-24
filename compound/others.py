"""Can the recorded redesigns win if most of their bill is forgiven?"""
from fractions import Fraction
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from rewire.verify import verify
from tools.record import require, save

OUT = Path('compound/others.json')
PULSE = Path('journal/device/traces.zip')
WIRE = Path('rewire/evidence.zip')
PROG = Path('edgepulse/comparison.json')
WIRED = Path('edgepulse/results.json')
PIN = {
    PROG: '8b69a00ad0bc7a5f2d0be6945d0a07dee96d03e8a6c8a35db8986a6c8daa56b6',
    WIRED: '247dc23afcc48b4fcebb907911432fce6d1d29e4727c361ad82d947f2e8b8ab3',
    PULSE: 'd6d9d67859fa31e3ab59ae813cdb842d99fa4e57d3cf395ff0ea0e4b6714a6cc',
    WIRE: '97697e03bea30c17969d70127eeadbbc868f2728d51d3033ba992601a4c1ea66',
}


def markers(trace, record, history, stages, n):
    """Literal launch markers survive the compression of the PCPI records."""
    events = [list(map(int, line.split()[1:4])) for line in trace.splitlines()
              if line.startswith(b'E ')]
    require([s['g'] for s in record['rounds']] == list(stages), 'round indices')
    require(events[-1][:2] == [7, 0] and events[-1][2]+8194 == record['ticks'],
            'terminal tick')
    starts, emissions, reads = [], [], []
    for tag, value, clock in events:
        if tag == 3:
            starts.append(value)
        elif tag == 8:
            reads.append((value, clock+8194))
        elif tag == 5:
            emissions.append((value, clock+8194))
    expected = [g for g in stages for _ in range(n if g else 1)]
    require(starts == expected == [g for g, t in reads], 'service count')
    require(len(emissions) == len(stages), 'emissions')
    for r, (choice, tick) in zip(record['rounds'], emissions, strict=True):
        g = r['g']
        stop = max(t for j,t in reads if j == g)
        require(choice == history[g+1] and tick == r['emit'] and stop == r['end']
                and tick-stop == r['search'] > 0, 'search marker')


def oracle(wired, prog, fixed):
    """Lower bound on mixed search time minus upper bound on fixed time."""
    require(len(wired) == len(prog) == 4 and fixed > 0, 'geometry')
    delta = sorted(w-p for w,p in zip(wired, prog, strict=True))
    require(delta[0] > 0, 'wired stage faster')
    rows = {}
    for k in range(1,5):
        gap = sum(prog)+sum(delta[:k])-fixed
        # Independent enumeration includes infeasible cross-launch combinations.
        brute = min(sum((w if flag else p) for w,p,flag in zip(wired, prog, flags))
                    for flags in product((0,1), repeat=4) if sum(flags) >= k)
        require(gap == brute-fixed and gap > 0, 'oracle could catch fixed')
        rows[str(k)] = gap
    return rows


def pulse():
    names = ('optical','pen_optical','pen_semeion','semeion','zero')
    records = json.loads(PULSE.with_name('results.json').read_bytes())['cases']
    require(set(records) == set(names), 'case coverage')
    cases, used = {}, set()
    with ZipFile(PULSE) as z:
        for name in names:
            runs = records[name]['runs']
            history = records[name]['history']
            require(runs['serial'] == runs['s-0-4'], 'duplicate alias')
            launches = {f's-{g}-{l}':range(g,g+l) for g in range(4) for l in range(1,5-g)}
            launches.update({f'w-{g}-{h}-{l}':range(g,g+l) for g in range(4)
                             for h in range(g+1) for l in range(1,5-g if g==h else 2)})
            require(set(launches) == set(runs)-{'serial'} and len(launches)==26, 'launch keys')
            low = {x:[[] for _ in range(4)] for x in ('w','s')}
            for key, stages in launches.items():
                require(len(runs[key])==3, 'batch coverage')
                for n, record in enumerate(runs[key], 1):
                    prefix = f'{name}-{key}-{n}/'
                    require(record == json.loads(z.read(prefix+'complete.json'))['record'],
                            'launch receipt')
                    markers(z.read(prefix+'trace'), record, history, stages, n)
                    used.add(prefix+'trace')
                    for row in record['rounds']:
                        low[key[0]][row['g']].append(row['search'])
            w, p = ([min(v) for v in low[i]] for i in ('w','s'))
            one = [max(r['ticks'] for r in runs[f's-{g}-1']) for g in range(4)]
            full = max(r['ticks'] for r in runs['s-0-4'])
            require(all(s > f for s,f in zip(w,one)), 'single stage')
            cases[name] = dict(wired_min_search=w, programmable_min_search=p,
                               programmable_max_launch=one, fixed_max_ticks=full,
                               margin_ticks_by_min_wired=oracle(w,p,full))
        require(len(used)==390 and used=={k for k in z.namelist() if k.endswith('/trace')},
                'trace coverage')
    return cases


def clock_stress(cases):
    # Give the challenger's flexible and wired stages their fastest internal
    # routed clock estimates, even when inconsistent with the winning binary.
    def hz(routes):
        require([r['seed'] for r in routes]==[7,19,41], 'placement seeds')
        return [round(r['mhz']*10**6) for r in routes]
    clocks = hz(json.loads(PROG.read_bytes())['serial_board'])
    boards = json.loads(WIRED.read_bytes())['boards']
    best = max(h for key,b in boards.items() if key.startswith('wired-') for h in hz(b['routes']))
    safe = []
    for name,record in cases.items():
        for flags in product((0,1),repeat=4):
            if not any(flags):
                continue
            w = sum(t for t,f in zip(record['wired_min_search'],flags) if f)
            p = sum(t for t,f in zip(record['programmable_min_search'],flags) if not f)
            available = Fraction(record['fixed_max_ticks'],min(clocks))-Fraction(p,max(clocks))
            require(available > 0, 'clock order')
            margin = Fraction(w,best)-available
            require(margin>0, 'clock stress caught fixed')
            safe.append((margin,name,w/available))
    return dict(slowest_fixed_hz=min(clocks), fastest_programmable_hz=max(clocks),
                fastest_wired_hz=best, minimum_lead_ns=int(min(safe)[0]*10**9),
                minimum_lead_case=min(safe)[1],
                minimum_necessary_wired_hz=int(min(v for _,_,v in safe))+1)


def board(z, name):
    rec = json.loads(z.read(name+'/complete.json'))
    path = name+'/'+rec['attempt']+'/'
    require(rec['fit'] and [r['seed'] for r in rec['routes']]==[7,19,41], 'routing')
    sizes = []
    for r in rec['routes']:
        key = path+'route'+str(r['seed'])
        bit = z.read(key+'.bit')
        fmax, = json.loads(z.read(key+'.json'))['fmax'].values()
        require(sha256(bit).hexdigest()==r['bit'] and len(bit)==r['bytes'] and
                fmax['achieved']==r['mhz']>=25 and r['TRELLIS_COMB']<=2400 and
                r['TRELLIS_FF']<=650 and r['DP16KD']<=16 and
                r['MULT18X18D']==r['ALU54B']==0, 'device bound')
        sizes.append(len(bit))
    if name=='fixed':
        return
    wall = {}
    for line in z.read(path+'events.jsonl').splitlines():
        e = json.loads(line, parse_float=Fraction)
        require(e['exit']==0 and e['stage'] not in wall and e['wall_s']>0, 'stage price')
        wall[e['stage']] = e['wall_s']
    common = ['proof','mutant','synth']
    # Round each measured cost DOWN to whole nanoseconds to favor redesign.
    costs = [rec['generate_ns'] + sum(int(10**9*wall[k]) for k in
             common+['pnr'+str(s),'pack'+str(s)]) for s in (7,19,41)]
    return min(sizes), min(costs)


def trial(z, name, fw):
    rec = json.loads(z.read(name+'/complete.json'))
    base = name+'/'+rec['attempt']+'/'
    task = json.loads(z.read(base+'input.json'))
    require(task['fixed']==name.endswith('f'), 'wrong execution arm')
    data = verify(task, fw, z.read(base+'sim.out').decode(), 400000)
    require(all(rec[k]==v for k,v in data.items()), 'execution receipt')
    return data


def barrier(fixed_ticks, bytes_min, build_ns):
    """Either charge by itself must cover the entire fixed *history*."""
    time = 40*fixed_ticks
    require(bytes_min*100 > time > 0 and build_ns > time, 'free execution wins or ties')
    return dict(fixed_ns=time, ideal_transfer_only_loss_ns=bytes_min*100-time,
                minimum_integer_bytes_per_s_to_win=bytes_min*10**9//time+1,
                setup_fraction_to_tie=str(Fraction(time,build_ns)))


def rewire():
    histories, sizes, builds = {}, [], []
    with ZipFile(WIRE) as z:
        board(z,'fixed')
        fw = z.read('fw/try0/guest.bin')
        stop = json.loads(z.read('stop2.json'))
        require(stop['g']==3 and stop['reason']=='not enough distinct candidates',
                'failed lineage')
        for i in range(6):
            fixed, new, gains, volume, setup = 0, 0, [], 0, 0
            for g in range(4):
                if g:
                    size, build = board(z,f'chip{i}_{g}')
                    sizes.append(size)
                    builds.append(build)
                    volume += size
                    setup += build
                if i==2 and g==3:
                    require(stop['rows']==w['next'], 'unexpected stopping point')
                    break
                f = trial(z,f'l{i}g{g}f',fw)
                w = trial(z,f'l{i}g{g}w',fw) if g else f
                require(all(f[k]==w[k] for k in ('tried','gate','next')), 'output mismatch')
                fixed += f['total']
                new += w['total']
                if g:
                    a,b = f['stats']['0'],w['stats']['0']
                    delta = a['search']-b['search']
                    require(delta==a['ops'][0]==b['ops'][0] and delta>0 and
                            f['total']-w['total']==delta+2588+128 and
                            f['stats']['3']['setup']-w['stats']['3']['setup']==2588 and
                            f['stats']['3']['service']-w['stats']['3']['service']==128,
                            'unexplained effect')
                    gains.append(delta)
            histories[str(i)] = dict(complete=i!=2, fixed_ticks=fixed, staged_ticks=new,
                                      search_gains=gains, bytes_min_total=volume,
                                      one_route_min_ns_total=setup)
    require(len(sizes)==18 and sum(len(r['search_gains']) for r in histories.values())==17,
            'transition coverage')
    worst = max(r['fixed_ticks'] for r in histories.values())
    return dict(histories=histories, smallest_image_bytes=min(sizes),
                cheapest_measured_build_ns=min(builds), **barrier(worst,min(sizes),min(builds)))


def collect():
    for path,digest in PIN.items():
        require(sha256(path.read_bytes()).hexdigest()==digest, 'archive changed')
    data = pulse()
    return dict(pulse=data, clock=clock_stress(data), rewire=rewire(), archives={str(k):v for k,v in PIN.items()})


if __name__=='__main__':
    report = collect()
    if sys.argv[1:]==['--write']:
        save(OUT,report)
    else:
        require(len(sys.argv)==1 and report==json.loads(OUT.read_bytes()), 'report drift')
    print('390 launches, 18 rebuilt devices, 17 later searches. Both lower bounds verified.')
