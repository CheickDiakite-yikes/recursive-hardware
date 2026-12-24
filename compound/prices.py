"""A fixed competitor and the cost of the first two additions in Ring.

Offline, read-only unless --write is supplied. Check exact timings against
the recorded study digest and the machine's emitted trace records.
"""

from decimal import Decimal
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

ARCHIVE = Path('ring/evidence/study.zip')
DIGEST = '3cf4f1df2c294d1966a2341f2e909878f56c3c1bd247a658689b771e7bba9107'
OUT = Path('compound/prices.json')
LIMITS = {'TRELLIS_COMB': 2400, 'TRELLIS_FF': 650, 'DP16KD': 16, 'MULT18X18D': 0, 'ALU54B': 0}
PLACE = (7, 19, 41)
TICK = 40  # integer ns at 25 MHz


def need(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def ceiling(value):
    return -(-value // 1)


def price_bounds(events, codegen, elapsed):
    """Integer nanosecond bounds on logged prices, rounded out once per subtotal."""
    need(
        [e['stage'] for e in events] == ['proof', 'verilate', 'synth', 'pnr7', 'pnr19', 'pnr41'],
        'hardware commands',
    )
    need(
        all(e['exit'] == 0 and 'timeout' not in e and e['wall_s'] > 0 for e in events)
        and codegen >= 0,
        'invalid hardware event',
    )
    fees = {e['stage']: Fraction(e['wall_s']) * 10**9 for e in events}
    routes = [fees['pnr' + str(i)] for i in PLACE]
    common = Fraction(codegen) * 10**9 + fees['proof'] + fees['synth']
    all_three = common + sum(routes)
    total = Fraction(elapsed) * 10**9
    need(total >= all_three + fees['verilate'], 'step shorter than recorded work')
    return dict(
        build_lo=int(all_three),
        build_hi=ceiling(all_three),
        routes_lo=int(sum(routes)),
        one_lo=int(common + min(routes)),
        one_hi=ceiling(common + max(routes)),
        step_hi=ceiling(total),
    )


def core(ids):
    return '-'.join(map(str, sorted(ids))) or 'empty'


def route_bounds(routes, accepted=True):
    need([r['seed'] for r in routes] == list(PLACE), 'missing placements')
    fits = all(r['mhz'] >= 25 and all(0 <= r[k] <= m for k, m in LIMITS.items()) for r in routes)
    need(fits == accepted, 'hardware cap')
    return min(Fraction(r['mhz']) for r in routes), max(Fraction(r['mhz']) for r in routes)


def read_cores(z):
    out = {}
    folders = [
        s[: -len('hardware.json')]
        for s in z.namelist()
        if s.startswith('cores/') and s.endswith('/hardware.json')
    ]
    for path in folders:

        def read(file):
            return json.loads(z.read(path + file), parse_float=Decimal)

        hw, step = read('hardware.json'), read('done.json')
        name = path.split('/')[1]
        need(
            hw == step['result'] and hw['rtl_sha'] == digest(z.read(path + 'extension.v')),
            'core identity',
        )
        need(
            hw['ids']
            == (
                list(range(256))
                if name == 'all'
                else [] if name == 'empty' else [int(k) for k in name.split('-')]
            ),
            'wrong rules',
        )
        need(
            b'SAT proof finished - no model found: SUCCESS!' in z.read(path + 'proof.out'),
            'unresolved implementation proof',
        )
        for r in hw['routes']:
            raw = read('route' + str(r['seed']) + '.json')
            (clock,) = raw['fmax'].values()
            need(
                float(r['mhz']) == float(clock['achieved'])
                and all(r[k] == raw['utilization'][k]['used'] for k in LIMITS),
                'route drift',
            )
            r['mhz'] = clock['achieved']
        slow, fast = route_bounds(hw['routes'], hw['fits'])
        raw = z.read(path + 'events.jsonl')
        need(digest(raw) == step['files']['events.jsonl'], 'price drift')
        events = [json.loads(x, parse_float=Decimal) for x in raw.splitlines()]
        out[name] = dict(
            lo=slow,
            hi=fast,
            fits=hw['fits'],
            exe=hw['exe_sha'],
            **price_bounds(events, hw['codegen_s'], step['wall_s']),
        )
    need(len(out) == 289, 'core coverage')
    return out


def events(raw, meta):
    """Unpack the 256 proposal words, emission and the time before timed work."""
    lines = raw.splitlines()
    need(len(lines) == 259 and lines[0] == b'E 2 0 0 0 0', 'wrong start or count')
    end = lines[-1].split()
    need(end[0] == b'M' and len(end) == 11, 'missing final record')
    n, start, stop, retired, calls, accepted = map(int, end[1:7])
    need(
        n + start == stop
        and start == 100
        and calls == accepted == meta['custom']
        and retired == meta['ret']
        and meta['cycles'] == n
        and start == meta['start']
        and meta['complete']
        and meta['candidates'] == 256,
        'timing record',
    )
    seq = [x.split() for x in lines[1:-1]]
    need(
        all(len(r) == 6 and r[:2] == [b'E', b'3'] for r in seq[:-1])
        and seq[-1][:2] == [b'E', b'7']
        and list(map(int, seq[-1][3:])) == [n, retired, calls],
        'emission time',
    )
    words = [int(r[2]) for r in seq]
    need(
        sorted(x >> 24 for x in words[:-1]) == list(range(256))
        and words[-1] == (meta['winner'] << 24 | meta['loss']),
        'proposals',
    )
    return words


def pair(z, path, branches, names, prefix, hw, winner, loss, totals, modes):
    traces = []
    for branch, name, mode, expected in zip(branches, names, modes, totals, strict=True):
        arm = path + '/' + branch
        folder = arm.rsplit('/', 1)[0]
        initial = json.loads(z.read(folder + '/initial.json'))
        meta = json.loads(z.read(arm + '.json'))
        need(
            initial['prefix'] == prefix
            and initial['exe'] == hw[name]['exe']
            and meta['checkpoint'] == initial['checkpoint']
            and meta['mode'] == mode
            and meta['cycles'] == expected
            and meta['winner'] == winner
            and meta['loss'] == loss,
            'wrong branch',
        )
        traces.append(
            (
                initial['image'],
                initial['truth'],
                initial['firmware'],
                meta['start'],
                events(z.read(arm + '.out'), meta),
            )
        )
    need(traces[0] == traces[1], 'unequal work or startup')
    oracle = json.loads(z.read(path + '/oracle.json'))
    recorded = [
        i << 24 | take << 23 | blocks << 16 | score for i, score, blocks, take in oracle['bounds']
    ]
    need(
        traces[0][-1][:-1] == recorded and (winner, loss) == (oracle['id'], oracle['loss']),
        'archived oracle drift',
    )
    return meta['custom']


def qualify(z, base, child, parent, now, r, hw):
    """Replay the frozen common admission rule, including both validation jobs."""
    stage = r['stage']
    need(
        r['budget'] == (4_000_000, 500_000, 700_000)[stage] and len(r['validation']) == 2,
        'wrong protocol',
    )
    ref = json.loads(z.read(base + '/search/oracle.json'))
    need(r['second'] == ref['runner_up'] >= r['loss'], 'wrong runner-up')
    a = b = 0
    for i, v in enumerate(r['validation']):
        va, vb = v['cycles']['parent'], v['cycles']['child']
        pair(
            z,
            base + f'/v{i}',
            ('parent/result', 'child/result'),
            (parent, child),
            now,
            hw,
            v['id'],
            v['loss'],
            (va, vb),
            (2 if stage else 0, 1),
        )
        a += va
        b += vb
    fits = hw[parent]['fits'] and hw[child]['fits']
    flags = {
        'capacity': not fits,
        'nonunique': r['second'] == r['loss'],
        'accuracy': r['loss'] > 512,
        'gain': 20 * b > 19 * a,
    }
    need(
        [k for k, fail in flags.items() if fail] == r['reasons']
        and r['local_ok'] == (not r['reasons']),
        'incorrect qualification',
    )
    return a + b


def comparison(seed, stage, times, calls, specialist, bank):
    on, fixed = times
    need(on > fixed > 0 and calls > 0, 'bank failed strict cycle dominance')
    ratio = on * bank['lo'] / (fixed * specialist['hi'])
    need(ratio > 1, 'adverse placement')
    return dict(
        id=[seed, stage],
        on=on,
        bank=fixed,
        ticks=on - fixed,
        ratio=ratio,
        per_op=Fraction(on - fixed, calls),
    )


def endpoint(rows):
    """Compute infima separately. The minimizing inputs can differ."""
    out = dict(n=len(rows), staged=sum(r['on'] for r in rows), bank=sum(r['bank'] for r in rows))
    for k in ('ticks', 'ratio', 'per_op'):
        least = min(rows, key=lambda r: r[k])
        value = least[k]
        out['min_' + k] = [value if k == 'ticks' else str(value), *least['id']]
    return out


def charge(front, fixed, ticks):
    """Use actual startup lead to give the maximum allowed extra serial cost."""
    need(len(front) == 2 and ticks > 0, 'two active additions')
    s = sum(f['build_lo'] for f in front) - fixed['build_hi']
    lower = sum(f['routes_lo'] for f in front) - fixed['step_hi']
    one = sum(f['one_lo'] for f in front) - fixed['one_hi']
    need(min(s, lower, one) > 0, 'setup advantage lost')
    # Number of repeats needed by a cold bank against a free installed fleet.
    repeats = crossing(fixed, ticks)
    return dict(build_ns=s, stress_ns=lower, one_ns=one, repeats=repeats)


def crossing(fixed, ticks):
    """First strictly faster pass count, with hardware setup common except the bank."""
    n = fixed['build_hi'] // (ticks * TICK) + 1
    need(
        (n - 1) * TICK * ticks <= fixed['build_lo'] and n * TICK * ticks > fixed['build_hi'],
        'ambiguous startup crossing',
    )
    return n


def audit(z):
    """Check timing and price records directly. No report CSV is an input."""
    hw = read_cores(z)
    fixed = hw['all']
    need(fixed['fits'] and hw['empty']['fits'], 'baseline capacity')
    raw = json.loads(z.read('report.json'))
    need(
        len(raw) == 288
        and [(r['seed'], r['stage']) for r in raw]
        == [(s, j) for s in range(10001, 10097) for j in range(3)],
        'stream coverage',
    )
    rows, chains, fronts = [], [], set()
    validation_ticks = admitted_ticks = stopped_ticks = 0
    shared, stopped = {'empty'}, {'empty'}
    for offset in range(0, len(raw), 3):
        sequence = raw[offset : offset + 3]
        work, charges, selected, valid = [], [], [], True
        seed = sequence[0]['seed']
        for j, r in enumerate(sequence):
            base = f'p{seed}/g{j}'
            admission = json.loads(z.read(base + '/admission.json'))
            need(
                admission == {k: v for k, v in r.items() if k != 'held'}
                and r['prefix'] == selected
                and r['prior_ok'] == valid
                and r['proposal'] not in selected,
                'eligibility or prefix drift',
            )
            now = [*selected, r['proposal']]
            parent, child = core(selected), core(now)
            checked = qualify(z, base, child, parent, now, r, hw)
            validation_ticks += checked
            if valid:
                stopped_ticks += checked
                stopped.add(child)
            if sequence[-1]['eligible']:
                admitted_ticks += checked
                shared.add(child)
            valid &= r['local_ok']
            need(valid == r['eligible'], 'incorrect cumulative qualification')
            if j < 2:
                need(hw[parent]['fits'] and hw[child]['fits'], 'rejected intermediate hardware')
                charges.append(hw[child])
                if sequence[-1]['eligible']:
                    fronts.add(child)
            need(
                r['success_on'] == (valid and r['cycles_on'] <= r['budget'])
                and r['bank_success'] == (valid and r['bank'] <= r['budget']),
                'deadline classification',
            )
            search = (r['cycles_on'], r['bank'])
            uses = pair(
                z,
                base + '/search',
                ('fork/fixed_on', 'bank/full'),
                (parent, 'all'),
                selected,
                hw,
                r['proposal'],
                r['loss'],
                search,
                (int(j > 0), 3),
            )
            a = comparison(seed, j, search, uses, hw[parent], fixed)
            hold = r['held']
            demand = (hold['cycles']['child'], hold['cycles']['bank'])
            uses = pair(
                z,
                base + '/hold',
                ('child/result', 'bank/result'),
                (child, 'all'),
                now,
                hw,
                hold['id'],
                hold['loss'],
                demand,
                (1, 3),
            )
            b = comparison(seed, j, demand, uses, hw[child], fixed)
            work.append((a, b))
            rows.append((r, a, b))
            selected = now
        if valid:
            delta = sum(a['ticks'] for a, b in work)
            held = sum(b['ticks'] for a, b in work)
            chains.append(
                dict(
                    seed=seed,
                    search_ticks=delta,
                    hold_ticks=held,
                    **charge(charges, fixed, delta),
                )
            )
    need(
        len(chains) == 88 and all(not r['success_on'] or r['bank_success'] for r in raw),
        'chain or deadline comparison',
    )
    need(len(fronts) == 175, 'distinct build count')
    # Shared-qualification sensitivity. Charge one cold bank and give the
    # specialist every required hardware build, including the initial one.
    search_total = sum(c['search_ticks'] for c in chains)
    both_total = search_total + sum(c['hold_ticks'] for c in chains)
    until_failure = sum(a['ticks'] for r, a, _ in rows if r['prior_ok'])
    plus_held = until_failure + sum(b['ticks'] for r, _, b in rows if r['eligible'])

    def certificate(key):
        c = min(chains, key=lambda v: v[key] + TICK * v['search_ticks'])
        return dict(seed=c['seed'], margin_ns=c[key] + TICK * c['search_ticks'])

    def deadline(key):
        return sum(all(r[key] for r in raw[i : i + 3]) for i in range(0, len(raw), 3))

    return dict(
        archive_sha256=DIGEST,
        time_ns_per_tick=TICK,
        hardware=dict(
            cores=len(hw),
            fit=sum(v['fits'] for v in hw.values()),
            bank={k: v for k, v in fixed.items() if k.endswith(('_lo', '_hi'))},
            active_unique=len(fronts),
            active_three_seed_lo_ns=sum(hw[k]['build_lo'] for k in fronts),
        ),
        shared_qualification=dict(
            full_validation_ticks=validation_ticks,
            chains_validation_ticks=admitted_ticks,
            chains_distinct_cores=len(shared),
            stop_validation_ticks=stopped_ticks,
            stop_distinct_cores=len(stopped),
            stop_three_seed_lo_ns=sum(hw[k]['build_lo'] for k in stopped),
            chains_three_seed_lo_ns=sum(hw[k]['build_lo'] for k in shared),
        ),
        full_search=endpoint([a for _, a, _ in rows]),
        full_hold=endpoint([b for _, _, b in rows]),
        stop_at_rejection_search=endpoint([a for r, a, _ in rows if r['prior_ok']]),
        qualified_hold=endpoint([b for r, _, b in rows if r['eligible']]),
        chains_search=endpoint(
            [a for i, (_, a, _) in enumerate(rows) if raw[i // 3 * 3 + 2]['eligible']]
        ),
        chains_hold=endpoint(
            [b for i, (_, _, b) in enumerate(rows) if raw[i // 3 * 3 + 2]['eligible']]
        ),
        chain_deadlines=dict(staged=deadline('success_on'), bank=deadline('bank_success')),
        min_one_pass={k: certificate(k) for k in ('build_ns', 'stress_ns', 'one_ns')},
        strict_rounds_for_bank_vs_free_fleet=dict(
            search=crossing(fixed, search_total),
            with_hold=crossing(fixed, both_total),
            stop_search=crossing(fixed, until_failure),
            stop_with_hold=crossing(fixed, plus_held),
        ),
        chains=chains,
    )


def collect(path=ARCHIVE):
    h = sha256()
    with path.open('rb') as stream:
        for part in iter(lambda: stream.read(65536), b''):
            h.update(part)
    need(h.hexdigest() == DIGEST, 'archive digest')
    with ZipFile(path) as z:
        need(len(set(z.namelist())) == len(z.namelist()), 'duplicate archive member')
        return audit(z)


if __name__ == '__main__':
    data = collect()
    if sys.argv[1:] == ['--write']:
        tmp = OUT.with_suffix('.tmp')
        tmp.write_text(json.dumps(data, sort_keys=True, indent=2) + '\n')
        tmp.replace(OUT)
    else:
        need(
            len(sys.argv) == 1 and data == json.loads(OUT.read_bytes()), 'price certificate drift'
        )
    print(
        'Verified',
        len(data['chains']),
        'complete chains and',
        data['full_search']['n'],
        'searches. Minimum one-pass serial savings in ns',
        data['min_one_pass'],
    )
