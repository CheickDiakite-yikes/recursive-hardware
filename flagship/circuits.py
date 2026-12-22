"""Offline cross-checks for Six choices left, Pulse and Pulse II.

Call collect() at the repository root. Times come from the archived ledgers.
Each study has its own setup policy. The returned seconds are not pooled.
"""
import csv
from hashlib import sha256
import json
from math import comb, isclose
from pathlib import Path
from statistics import mean
from zipfile import ZipFile
import zlib


HZ = 25_000_000
LOAD = 8193
SEEDS = [7, 19, 41]


def _check(condition, message):
    if not condition:
        raise ValueError(message)


def _close(x, y):
    _check(isclose(x, y, rel_tol=1e-12, abs_tol=1e-12), f'ledger disagreement {x} vs {y}')


def _six(read):
    rows = list(csv.DictReader(read('rewire/transitions.csv').decode().splitlines()))
    histories = list(csv.DictReader(read('rewire/histories.csv').decode().splitlines()))
    summary = json.loads(read('rewire/analysis.json'))
    costs = json.loads(read('rewire/costs.json'))
    capacity = json.loads(read('rewire/capacity.json'))['blocks']['2']
    with ZipFile(read('rewire/evidence.zip', path=True)) as z:
        stop = json.loads(z.read('stop2.json'))
        graph = stop['rows']
        _check(graph == json.loads(z.read('l2g2w/complete.json'))['next'], 'blocked parent')
        images = [k for k in z.namelist() if k.endswith('.bit')]
    # Count all masks without enumerating two billion of them. Only five
    # intermediate vertices can contribute a path. Weight the other choices.
    live = [j for j in range(32) if graph[j] and any(r >> j & 1 for r in graph)]
    _check(live == capacity['full']['live'] and len(live) == 5, 'live intermediates')
    full, seen = {}, {}
    for m in range(1 << len(live)):
        product = [0]*32
        for i, row in enumerate(graph):
            for k, j in enumerate(live):
                if m >> k & 1 and row >> j & 1:
                    product[i] |= graph[j]
        count = sum(comb(32-len(live), j-m.bit_count()) for j in range(16,24))
        for table, ids in [(full, range(32)), (seen, capacity['probes'])]:
            key = tuple(product[i] for i in ids)
            table[key] = table.get(key,0)+count
    legal = sum(comb(32,j) for j in range(16,24))
    for table, key in [(full,'full'), (seen,'seen')]:
        _check(sum(table.values()) == legal and sorted(table.values()) == capacity[key]['classes'],
               'history 2 equivalence classes')
    complete = [r for r in histories if r['complete'] == '1']
    designs = sum(int(r['builds']) for r in histories)
    _check((legal,len(full),len(seen)) == (2432990670,6,4) and len(capacity['probes']) == 12,
           'blocked search')
    _check((len(histories),len(complete),len(rows),designs) == (6,5,17,18)
           and len(images) == summary['images'] == (1+designs)*3 == 57, 'circuit counts')
    calls = sum(int(r['calls']) for r in rows)
    _check(calls == costs['calls'] == 1144 and all(
        int(r['fixed'])-int(r['new']) == int(r['saving']) == int(r['calls']) for r in rows),
        'two-step cycle differences')
    for r in histories:
        _close(float(r['penalty_s']), float(r['setup_s'])+float(r['configuration_s'])
               -(int(r['fixed'])-int(r['wired']))/HZ)
    penalty = mean(float(r['penalty_s']) for r in complete)
    _close(penalty, summary['complete_only_penalty_s'])
    _close(penalty, costs['mean_complete']['penalty_s'])
    prefix = mean(float(r['penalty_s']) for r in histories)
    _close(prefix, summary['observed_prefix_penalty_s'][0])
    last = [r for r in rows if r['gen'] == '3']
    def reduction(key):
        return mean(1-int(r['new'])/int(r[key]) for r in last)
    return dict(histories=len(histories), complete=len(complete), designs=designs,
                bitstreams=len(images), comparisons=len(rows), calls=calls,
                cycles_saved=sum(int(r['saving']) for r in rows), penalty_s=penalty,
                prefix_penalty_s=prefix, legal_settings=legal, distinct_graphs=len(full),
                probe_answers=len(seen), final_vs_first=reduction('only_first'),
                final_vs_programmable=reduction('fixed'),
                fixed_s=costs['mean_complete']['static_s'], rebuilt_s=costs['mean_complete']['wired_s'])


def _bitmap(x):
    # First pixel is the least significant bit. Do not mirror the drawing.
    return [format((x >> j) & 255, '08b')[::-1] for j in range(0,64,8)]


def _quality(n, counts, pooled, **extra):
    _check(len(counts) == 5 and all(0 <= x <= n for x in [*counts,pooled]), 'accuracy range')
    return dict(n=n, correct=counts, before=counts[0], after=counts[-1], pooled=pooled, **extra)


def _pulse(read):
    p = json.loads(read('pulse/results.json'))
    read('pulse/receipts.zip', path=True, expected=p['archive_sha256'])
    t = json.loads(read('pulse/transfer.json'))
    support = json.loads(read('pulse/support.json'))
    noise = json.loads(read('pulse/noise.json'))
    demo, accuracy, ledger = p['demo'], p['accuracy'], p['ledger']
    centers = [int(c,16) for c in demo['centers']]
    masks = [int(r['mask'],16) for r in [*demo['stages'], demo['exact']]]
    varying = sum(1<<i for i in range(64) if len({(c>>i)&1 for c in centers}) > 1)
    _check(centers == support['centroids'] and varying == support['mask'] == masks[-1]
           and varying.bit_count() == support['count'] == 35, 'exact support')
    def scores(x, mask):
        return [((x ^ c) & mask).bit_count() for c in centers]
    def predict(x, mask):
        d = scores(x, mask)
        return d.index(min(d))
    positions = [i for i in range(64) if varying >> i & 1]
    for bit, w in zip(positions, support['witnesses'], strict=True):
        _check(w['bit'] == bit and w['x'] ^ w['y'] == 1 << bit and
               predict(w['x'],masks[0]) == w['class_x'] < w['class_y'] == predict(w['y'],masks[0]),
               'pixel witness')
    raw = zlib.decompress(read('pulse/data/optdigits.tes.zlib'))
    _check(sha256(raw).hexdigest() == '6ebb3d2fee246a4e99363262ddf8a00a3c41bee6014c373ed9d9216ba7f651b8',
           'UCI test data')
    archive = csv.DictReader(read('pulse/predictions.csv').decode().splitlines())
    hits, labels, example = [0]*6, [], None
    changed = gains = losses = 0
    for i, (line, r) in enumerate(zip(raw.splitlines(),archive,strict=True)):
        *pixels, y = map(int,line.split(b','))
        x = sum(1<<j for j,v in enumerate(pixels) if v >= 8)
        pred = [predict(x,m) for m in masks]
        _check((int(r['index']),int(r['pixels'],16),int(r['label'])) == (i,x,y) and
               pred == [int(r[k]) for k in ('g0','g1','g2','g3','g4','exact')]
               and pred[0] == pred[-1] and pred[4] == int(r['oneshot']), 'Pulse prediction')
        labels.append(y)
        for j,z in enumerate(pred):
            hits[j] += z == y
        changed += pred[0] != pred[4]
        gains += pred[0] != y == pred[4]
        losses += pred[0] == y != pred[4]
        if example is None and losses:
            def view(mask):
                d = scores(x,mask)
                return dict(mask=_bitmap(mask), visible=_bitmap(x & mask), pixels=mask.bit_count(),
                            prediction=d.index(min(d)), scores=d, tied=[k for k,v in enumerate(d) if v==min(d)])
            example = dict(index=i, number=i+1, label=y, bitmap=_bitmap(x), hex=f'{x:016x}',
                           before=view(masks[0]), after=view(masks[4]), exact=view(varying))
    _check((i+1,hits,changed,gains,losses) == (1797,[1395,1401,1364,1309,1271,1395],488,126,250)
           and hits == accuracy['test_hits'][:6] and example['index'] == 8
           and example['after']['tied'] == [1,4,8] and example['label'] == 8, 'Pulse test summary')
    one = accuracy['one_shot']
    _check(int(one['mask'],16) == masks[4] and sum(one['distribution'].values()) == 70
           and max(map(int,one['distribution'])) == one['correct']
           and one['distribution'][str(one['correct'])] == 1, 'pooled endpoint')
    counts = [sum(r[1] == r[j+2] for r in t['predictions']) for j in range(7)]
    _check(counts == t['correct'] == [230,223,212,210,211,213,230] and t['heldout'] == 312,
           'Semeion transfer')
    quality = dict(optical=_quality(len(labels),hits[:5],hits[4],exact=hits[5],
                                    changed=changed,gain=gains,loss=losses),
                   validation=_quality(152,accuracy['valid_hits'][:5],accuracy['valid_hits'][6],
                                       exact=accuracy['valid_hits'][5]),
                   semeion=_quality(t['heldout'],counts[:5],counts[5],exact=counts[6]))
    _check(quality['validation']['correct'] == [128,126,125,115,113]
           and t['exact_pixels'] == 60 and t['heldout'] == len(t['predictions']), 'other splits')
    stages = demo['stages'][:4]
    search = {field:[r['cycles'][k] for r in stages] for field,k in
              [('rebuilt','static'),('writable','live'),('software','software'),('generic','generic')]}
    _check(search['rebuilt'] == search['writable'] ==
           [r['search'] for r in p['forks']['chain']['arms']['0']['stages']], 'Pulse search')
    _check(ledger['static_cycles'] == sum(r['full_stage_cycles'] for r in ledger['steps'])+LOAD,
           'Pulse reload')
    _close(ledger['static_s'], ledger['static_cycles']/HZ + sum(r['new_build_s'] for r in ledger['steps']))
    _close(ledger['live_s'], ledger['chain_cycles_with_load']['0']/HZ)
    cost = dict(repeated_s=ledger['static_s'], writable_s=ledger['live_s'], retained_s=ledger['retained_s'],
                native_s=ledger['native_s']['neon'], repeated_cycles=ledger['static_cycles'],
                writable_cycles=ledger['chain_cycles_with_load']['0'], cold_repeated_s=ledger['static_cold_s'],
                cold_writable_s=ledger['live_cold_s'], cold_retained_s=ledger['retained_cold_s'])
    def cells(routes, field='TRELLIS_COMB'):
        _check([r['seed'] for r in routes] == SEEDS and len({r[field] for r in routes}) == 1, 'placements')
        return routes[0][field]
    hw = p['hardware']
    area = dict(direct=cells(hw['direct']), exact=cells(hw['reduced']), writable=cells(hw['live']),
                full_core=cells(hw['fixed-ffffffffffffffff']), exact_core=cells(hw[f'fixed-{varying:016x}']),
                semeion_direct=cells(t['circuits']['direct'],'cells'),
                semeion_exact=cells(t['circuits']['reduced'],'cells'))
    switch = [fixed-chosen for _,chosen,fixed in demo['comparisons']]
    _check(switch == [13624,13622,13624,13624,13624,13624]
           and noise['identical']['saving'] == switch[-1] and not any(p['gates'].values()), 'control')
    return dict(example=example, quality=quality, cells=area, search=search, cost=cost,
                exact_pixels=len(positions), semeion_exact_pixels=t['exact_pixels'],
                dropped_rows=[(masks[i]^masks[i+1]).bit_length()//8 for i in range(4)],
                switch_savings=switch, pooled_candidates=70), dict(optical=labels, semeion=[r[1] for r in t['predictions']])


def _edge_quality(q, labels):
    def evaluate(split, truth=None):
        stages = [s[split] for s in q['stages']]
        first, last = stages[0], stages[-1]
        n = first['n']
        if truth is not None:
            for r in stages:
                for prefix in ('','fixed_'):
                    actual = list(map(int, r[prefix+'predictions']))
                    _check(len(actual) == n and sum(y==z for y,z in zip(truth,actual,strict=True))
                           == r[prefix+'correct'], 'prediction tally')
        paired = last['vs_baseline']
        changed = sum(a!=b for a,b in zip(first['predictions'],last['predictions'],strict=True))
        _check(changed == paired['disagree'] and last['correct']-first['correct']
               == paired['gain']-paired['loss'], 'paired outcome')
        return _quality(n, [row['correct'] for row in stages], last['fixed_correct'],
                        changed=changed, gain=paired['gain'], loss=paired['loss'])
    size_four = q['stages'][-1]
    table = size_four['fixed_scores']
    _check(q['design_n'] == 512 and [m for m,_ in table] == [m for m in range(256) if m.bit_count()==4]
           and max(table,key=lambda r:r[1]) == [size_four['fixed_mask'],size_four['fixed_design_correct']],
           'pooled comparator')
    result = evaluate('test', labels)
    if q['stages'][0]['validation']:
        result['validation'] = evaluate('validation')
    return dict(result, overlap=q['overlap']['test'])


def _edge(read, labels):
    p = json.loads(read('edgepulse/results.json'))
    c = json.loads(read('edgepulse/comparison.json'))
    t = json.loads(read('edgepulse/terminal.json'))
    ticks = json.loads(read('edgepulse/ticks.json'))
    horizon = json.loads(read('edgepulse/horizon.json'))
    evidence = read('edgepulse/evidence.zip', path=True, expected=p['bundle'])
    terminal = read('edgepulse/terminal.zip', path=True, expected=t['archive'])
    _check(not p['passed'] and ticks['issues_per_search']==1280 and ticks['pairs_per_program']==9
           and ticks['aligned_candidate_calls_per_program']==69120, 'timing scope')
    programs = ticks['programs']
    for key, step in [('original',60), ('paired',39)]:
        row = programs[key]
        _check(row['first_gap']==0 and row['step']==row['tail']==row['candidate_shift']==step
               and row['last_gap']==1279*step and row['saving']==1280*step,'timing alignment')
    out = {}
    for case in ('optical','semeion','zero'):
        study, comp, end = p['data'][case], c['data'][case], t['data'][case]
        h = study['history']
        _check(h == comp['history'] == end['history'] and h[0]==0 and len(h)==5, 'history')
        choices = []
        for i, stage in enumerate(study['stages']):
            k = max(stage['scores'],key=lambda v:v[1])[0]
            _check(h[i] == stage['start'] and h[i+1] == stage['after'] == h[i] | (1<<k)
                   and h[i+1].bit_count() == i+1, 'greedy choice')
            choices.append(k)
        # Check identical final bitstreams, simulator state, RAM and trace, not just their labels.
        final = f'wired-{h[-1]:02x}'
        fork = f'fork-{case}-4-1-{final}-{h[-1]:02x}'
        with ZipFile(evidence) as a, ZipFile(terminal) as b:
            for filename in ('route7.bit','route19.bit','route41.bit','extension.v',
                             'system.v','debug.v','image.bin','state','sim.out'):
                folder = fork if filename in ('image.bin','state','sim.out') else final
                path = folder+'/'+filename
                data = a.read(path)
                _check(data and data==b.read(path) and sha256(data).hexdigest()
                       == end['terminal_matches'][filename], 'terminal mismatch '+path)
        events = end['events']
        lead = [e['repeated']-e['once'] for e in events]
        _check([sum(e['tag']==k for e in events) for k in (2,4,5)] == [128,26,4]
               and [e['value'] for e in events if e['tag']==5] == h[1:]
               and len(lead)==158 and min(lead)==3803, 'public output coverage')
        rebuilt = study['rebuilt']
        boards = [p['boards'][f'wired-{m:02x}'] for m in h]
        fw = p['firmware_s']['wired']
        serial = comp['full_score']['3']['0']['with_load']/HZ
        prices = end['schedules']
        _check([r['seed'] for r in prices] == SEEDS, 'placement seeds')
        for i, r in enumerate(prices):
            total = sum(d['cost_s'][i] for d in boards[1:])+rebuilt['cycles']/HZ
            once = serial + fw + boards[-1]['cost_s'][i] + LOAD/HZ
            _close(total, r['repeated_s'])
            _close(once, r['once_s'])
            _close(total-once, r['lead_s'])
            _close(r['cold_repeated_s']-r['cold_once_s'], r['cold_lead_s'])
            _check(min(r['lead_s'],r['cold_lead_s'],r['fresh_cold_lead_s'])>0,'hybrid ranking')
        price = prices[0]
        _close(price['repeated_s'], comp['wired_live_s'])
        _close(comp['serial_live_s'], serial)
        _close(comp['pack_only_s'], sum(b['parts_s']['pack7'] for b in boards[1:]))
        _close(price['cold_once_s'], comp['serial_cold_s'] + fw + boards[-1]['cost_s'][0] + LOAD/HZ)
        cost = dict(price, serial_s=serial, split_s=study['fixed']['split']['after_start_s'],
                    split_fast_s=comp['split_fast']['with_load']/HZ, guest_s=rebuilt['cycles']/HZ,
                    pack_s=comp['pack_only_s'], native_s=study.get('native_s'),
                    final_build_s=boards[-1]['cost_s'][0], wired_compile_s=fw,
                    min_lead_s=min(r['lead_s'] for r in prices),
                    min_cold_lead_s=min(r['cold_lead_s'] for r in prices))
        def savings(version):
            pairs = programs[version]['previous_newest_cycles'][case]
            delta = [a-b for a,b in pairs]
            _check(delta == [programs[version]['saving']]*3
                   == comp['scalar'][version+'_previous_minus_fresh_search'], 'search times')
            return delta
        shifts = [r['net_s'] for r in study['marginals']]
        _check(len(shifts)==3 and max(shifts)<0 and not study['gates']['paid'], 'net savings')
        timing = dict(step=programs['original']['step'], paired_step=programs['paired']['step'],
                      savings=savings('original'), paired_savings=savings('paired'),
                      events=len(lead), earlier=sum(v>0 for v in lead), min_lead=min(lead),
                      net_s=shifts, search=rebuilt['search'], issues=ticks['issues_per_search'],
                      candidate_calls=ticks['aligned_candidate_calls_per_program'])
        quality = _edge_quality(study['quality'], labels[case]) if case in labels else {}
        service = horizon['data'][case]
        out[case] = dict(choices=choices, history=h, cost=cost, timing=timing, quality=quality,
                         service=service, gates=study['gates'], first_scores=study['stages'][0]['scores'],
                         matches=end['terminal_matches'])
    _check(out['optical']['choices']==[2,1,0,5] and out['semeion']['choices']==[0,3,5,6]
           and out['zero']['choices']==[0,1,2,3], 'study identity')
    return out


def collect():
    """Return plain JSON values and the source files actually consumed."""
    sources = {}
    def read(name, path=False, expected=None):
        file = Path(name)
        raw = file.read_bytes()
        sources[name] = sha256(raw).hexdigest()
        _check(expected is None or expected == sources[name], 'changed '+name)
        return file if path else raw
    six = _six(read)
    pulse, labels = _pulse(read)
    edge = _edge(read,labels)
    _check(sources['rewire/evidence.zip'] == read('rewire/evidence.sha256').split()[0].decode(),
           'Six choices archive')
    for table, key in [('ticks','inputs'),('horizon','inputs'),('comparison','digests')]:
        for file, wanted in json.loads(read('edgepulse/'+table+'.json'))[key].items():
            name = 'edgepulse/'+file
            if name not in sources:
                read(name, path=True, expected=wanted)
            _check(sources[name] == wanted,'stale '+table)
    return dict(six=six, pulse=pulse, edgepulse=edge, sources=sources)
