"""Reprice every install-or-wait sequence on recorded Pulse II windows.

Only single-window launches of the original wired program enter the eight
schedules. Service repetition and uniform prices are sensitivity tests.
"""
from fractions import Fraction
from itertools import combinations
import json
from math import ceil, isclose
from pathlib import Path
import sys

from edgepulse import audit, terminal
from edgepulse.audit import HZ, LOAD, SEEDS
from edgepulse.run import key_for
from tools.record import require, save, sha

PATH = Path('flagship/schedules.json')
LABELS = ('optical', 'semeion', 'zero')


def winners(lines, fee):
    values = {k: base + n * fee for k, (base, n) in lines.items()}
    return sorted(k for k, v in values.items() if v == min(values.values()))


def envelope(lines):
    """Exact intervals on the lower envelope of tick totals plus per-build fees."""
    boundary = {Fraction(0)}
    for (a, i), (b, j) in combinations(lines.values(), 2):
        if i != j and (f := Fraction(a-b, j-i)) >= 0:
            boundary.add(f)
    cuts = sorted(boundary)
    out = []
    for i, x in enumerate(cuts):
        y = cuts[i+1] if i+1 < len(cuts) else x+2
        at, right = winners(lines, x), winners(lines, (x+y)/2)
        if not i or at != out[-1]['above'] or at != right:
            out.append(dict(fee=str(x), tied=at, above=right))
    return out


def verify_events(events, ref):
    require([(tag, value) for tag, value, _ in events] ==
            [(e['tag'], e['value']) for e in ref], 'different output or order')
    require(all(0 < e[2] < f[2] for e, f in zip(events, events[1:])), 'output clock')


def study(archive, raw, previous, case):
    d = raw['data'][case]
    history = d['history']
    ref = previous['data'][case]
    require(history == ref['history'] and len(history) == 5, 'history')
    boards = [audit.circuit(archive, f'wired-{m:02x}') for m in history]
    require(all(b['fit'] for b in boards) and HZ == 25_000_000, 'cap or clock')
    cells = [max(r['TRELLIS_COMB'] for r in b['routes']) for b in boards]
    # Validate all ten actual runs. Only the carried choices and the installed
    # pattern mask can vary between their job images at any given stage.
    segments = {}
    for g in range(4):
        images = set()
        for last in range(g+1):
            key = key_for(case, g, 1, 'wired', history[last], history[g])
            info = audit.validate_fork(archive, key)
            data = archive.data[key]
            images.add(data['image.bin'][:0x4800] + data['image.bin'][0x4804:])
            require(info['stages'] == [d['stages'][g]] and info['choice'] == history[g+1],
                    'state not composable')
            ticks = audit.total(info)
            events = terminal.outputs(data['sim.out'])
            require(len(events) == 41-g and events[-1][2] <= ticks, 'event count or bound')
            timing = info['arms']['0']['times'][0]
            segments[g, last] = (ticks, timing['service'], events)
        require(len(images) == 1, 'different inputs')
    end = key_for(case, 4, 1, 'wired', history[-1], history[-1])
    audit.validate_fork(archive, end)
    require(all(sha_in(archive, end, f) == ref['terminal_matches'][f]
                for f in ('image.bin','state','sim.out')), 'terminal program mismatch')
    plans = {}
    arrivals = {}
    rounds = [g for g in range(4) for _ in range(41-g)]
    for code in range(8):
        builds = [i for i in (1, 2, 3) if code >> (i-1) & 1]
        key = ''.join(map(str, builds)) or 'none'
        elapsed, service, last = 0, 0, 0
        events = []
        for g in range(4):
            if g in builds:
                last = g
            n, use, seq = segments[g,last]
            events.extend((t, v, elapsed+tick) for t, v, tick in seq)
            elapsed += n
            if g:
                service += use
        verify_events(events, ref['events'])
        arrivals[key] = [v[2] for v in events]
        plans[key] = dict(builds=builds, ticks=elapsed+LOAD, intermediate_service=service)
    require(arrivals['123'] == [e['repeated'] for e in ref['events']] and
            plans['123']['ticks'] == d['rebuilt']['cycles'], 'published four-build replay')
    require(len({tuple(v['builds']) for v in plans.values()}) == len(plans) == 8, 'coverage')
    base = plans['none']
    # Challenge the shared restart rule with the existing uninterrupted base run.
    key = key_for(case, 0, 4, 'wired', 0, 0)
    run = audit.validate_fork(archive, key)
    events = terminal.outputs(archive.data[key]['sim.out'])
    verify_events(events, ref['events'])
    require(run['stages'] == d['stages'], 'continuous choice sequence')
    leads = [a-e[2] for a,e in zip(arrivals['none'],events,strict=True)]
    ticks = audit.total(run)+LOAD
    continuous = dict(ticks=ticks, ticks_saved=base['ticks']-ticks,
                      earlier=sum(v>0 for v in leads), same=leads.count(0),
                      choice_lead_ticks=[t for t,e in zip(leads,events) if e[0]==5])
    fees = envelope({k: (v['ticks'], len(v['builds'])) for k,v in plans.items()})
    routes = []
    for idx, seed in enumerate(SEEDS):
        price = ref['schedules'][idx]
        check = [b['cost_s'][idx] for b in boards]
        require(price['seed'] == seed and min(check) > 0, 'placement or price')
        totals, flow, thresholds = {}, {}, {}
        baseline = check[4]+base['ticks']/HZ
        for key, plan in plans.items():
            steps = plan['builds']
            bill = sum(check[j] for j in steps)
            total = bill+check[4]+plan['ticks']/HZ
            totals[key] = total
            count = sum(boards[j]['routes'][idx]['bytes'] for j in steps)
            net = total-baseline
            if steps:
                saved = base['intermediate_service']-plan['intermediate_service']
                if saved > 0:
                    threshold = max(0, ceil(net*HZ/saved))
                    require((threshold-1)*saved < net*HZ <= threshold*saved, 'boundary')
                    thresholds[key] = threshold
            # Compare arrivals before each build, including all earlier builds.
            gaps = [(x-y)/HZ+sum(check[j] for j in steps if j<=g)
                    for x,y,g in zip(arrivals[key],arrivals['none'],rounds,strict=True)]
            flow[key] = dict(earlier=sum(t<0 for t in gaps), same=gaps.count(0),
                later=sum(t>0 for t in gaps), ticks_saved=base['ticks']-plan['ticks'],
                extra_s=net, extra_bytes=count,
                extra_with_transfer_s={str(m): net+count/(m*1e6) for m in (1,10,100)})
        require(isclose(totals['123'], price['repeated_s'],abs_tol=1e-9), 'published total')
        # Supplemental comparison to the earlier two-phase rival, with cold startup.
        cold = price['cold_repeated_s']-price['repeated_s']
        require(isclose(cold,check[0]+raw['firmware_s']['wired']), 'startup accounting')
        rival_boot = price['cold_once_s']-price['once_s']
        lags = [(e['repeated']-e['once'])/HZ+sum(check[1:1+g])+cold-rival_boot
                for g,e in zip(rounds,ref['events'],strict=True)]
        routes.append(dict(seed=seed, totals_s=totals, prefix_s=check, common_start_s=cold,
            arrival=flow, extra_batches_to_tie_or_beat=thresholds,
            versus_programmable_cold=dict(repeated_first=sum(t<0 for t in lags),
                lead_each_choice_s=[-t for t,e in zip(lags,ref['events']) if e['tag']==5],
                once_first=sum(t>0 for t in lags), simple_final_s=baseline+cold,
                programmable_final_s=price['cold_once_s'])))
    return dict(cells=cells, plans=plans, uniform_price=fees, routes=routes, continuous=continuous,
                windows={f'{g}/{h}':dict(ticks=n,service=s)
                         for (g,h),(n,s,_) in segments.items()})


def sha_in(archive, key, f):
    return archive.meta[key]['included'][f]


def collect():
    audit.guard()
    src = [audit.BUNDLE, audit.RESULTS, terminal.SUMMARY, Path('flagship/PLAN.md')]
    archive = audit.Archive(audit.BUNDLE)
    raw, reference = (json.loads(f.read_bytes()) for f in src[1:3])
    return dict(sources={str(f):sha(f) for f in src},
                cases={k:study(archive, raw, reference, k) for k in LABELS})


if __name__ == '__main__':
    result = collect()
    if sys.argv[1:] == ['--write']:
        save(PATH,result)
    else:
        require(len(sys.argv)==1 and json.loads(PATH.read_bytes())==result,'schedule drift')
    for name,s in result['cases'].items():
        print(name, s['cells'], s['uniform_price'])
        p = s['routes'][0]
        for k,v in s['plans'].items():
            print(k, v['ticks'], round(p['totals_s'][k],6), p['arrival'][k]['earlier'],
                  p['arrival'][k]['same'], p['extra_batches_to_tie_or_beat'].get(k))
        print(p['versus_programmable_cold'])
