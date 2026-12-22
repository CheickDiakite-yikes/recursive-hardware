"""Check the wired calendars directly from event stores and build receipts."""
from fractions import Fraction
from itertools import combinations
import json
from pathlib import Path
import unittest
from zipfile import ZipFile

from flagship import schedules


HZ, LOAD = 25_000_000, 8_193
SEEDS = (7, 19, 41)


def trace(archive, key):
    """Absolute store clocks already include the prefix. Charge the load and last tick."""
    _, arm = archive.read(key+'/sim.out').split(b'\nM 0\n')
    records, _ = arm.split(b'\nZ ', 1)
    return [(int(t), int(v), LOAD+1+int(c)) for op, t, v, c, *_ in
            map(bytes.split, records.splitlines()) if op == b'E']


def charges(archive, key, seed=None):
    """Return ticks, retaining the decimal precision of each host receipt."""
    stages = {e['stage']: e['wall_s'] for e in
              (json.loads(line, parse_float=Fraction)
               for line in archive.read(key+'/events.jsonl').splitlines())}
    if seed is None:
        return HZ * (stages['compiler'] + stages['flat'])
    generation = json.loads(archive.read(key+'/complete.json'))['generate_ns']
    bill = ('proof', 'mutant', 'traffic-build', 'traffic', 'synth', f'pnr{seed}', f'pack{seed}')
    return HZ * (Fraction(generation, 10**9) + sum(stages[k] for k in bill))


class Calendar(unittest.TestCase):
    def check_prices(self, lines, cuts):
        # A line cheapest at both ends is cheapest throughout. At ties the
        # greatest slope wins to the left, the smallest to the right.
        last, prior = None, []
        for cut in cuts:
            x = Fraction(cut['fee'])
            costs = {k: b + x*m for k, (b, m) in lines.items()}
            ties = sorted(k for k, c in costs.items() if c == min(costs.values()))
            self.assertEqual(ties, cut['tied'])
            lo, hi = min(lines[k][1] for k in ties), max(lines[k][1] for k in ties)
            if last is None:
                self.assertEqual(x, 0)
            else:
                self.assertGreater(x, last)
                self.assertGreater(hi, lo)
                self.assertEqual([k for k in ties if lines[k][1] == hi], prior)
            prior = [k for k in ties if lines[k][1] == lo]
            self.assertEqual(prior, cut['above'])
            last = x
        self.assertTrue(prior)
        self.assertEqual(lines[prior[0]][1], min(m for _, m in lines.values()))

    def check_boundary(self, total, service, wait, wait_use, n):
        self.assertIs(type(n), int)
        self.assertGreater(n, 0)
        self.assertGreater(total+(n-1)*service, wait+(n-1)*wait_use)
        self.assertLessEqual(total+n*service, wait+n*wait_use)

    def test_ties_and_corruption(self):
        lines = dict(a=(1, 4), b=(1, 5), c=(2, 2), d=(3, 0), e=(3, 0))
        cuts = schedules.envelope(lines)
        self.check_prices(lines, cuts)
        self.assertEqual([row['fee'] for row in cuts], ['0', '1/2'])
        cuts[1]['tied'].remove('c')  # optimal only at a single price
        with self.assertRaises(AssertionError):
            self.check_prices(lines, cuts)
        self.check_boundary(14, 1, 10, 3, 2)  # exactly equal after two copies
        for wrong in (1, 3):
            with self.assertRaises(AssertionError):
                self.check_boundary(14, 1, 10, 3, wrong)
        ref = [dict(tag=2, value=8), dict(tag=5, value=1)]
        for changed in [(2, 1, 1), (2, 8, 2), (5, 1, 1)]:
            with self.assertRaises(ValueError):
                schedules.verify_events([changed, (5, 1, 2)], ref)

    def test_real_calendars(self):
        cases = json.loads(Path('flagship/schedules.json').read_bytes())['cases']
        self.assertEqual(set(cases), {'optical', 'semeion', 'zero'})
        with ZipFile('edgepulse/evidence.zip') as wired, ZipFile('edgepulse/serial.zip') as serial:
            for case, result in cases.items():
                with self.subTest(case=case):
                    self.replay(wired, serial, case, result)

    def replay(self, wired, serial, case, result):
        # Recover the masks and all shared values from the rival itself.
        rival = trace(serial, '3-'+case)
        masks = [0] + [v for t, v, _ in rival if t == 5]
        outputs = [(t, v, c) for t, v, c in rival if t in (2, 4, 5)]
        self.assertEqual((len(masks), len(outputs)), (5, 158))
        chips = [f'wired-{m:02x}' for m in masks]
        runs = {}
        for g in range(4):
            for j in range(g+1):
                seq = trace(wired, f'fork-{case}-{g}-1-{chips[j]}-{masks[g]:02x}')
                self.assertEqual((seq[0][0], seq[-1][0]), (3, 7))
                end, = (c for t, _, c in seq if t == 8)
                runs[g, j] = seq
                self.assertEqual(result['windows'][f'{g}/{j}'],
                                 dict(ticks=seq[-1][2], service=end-seq[0][2]))
        self.assertEqual([r['seed'] for r in result['routes']], list(SEEDS))
        for route in result['routes']:
            seed = route['seed']
            prices = [charges(wired, k, seed) for k in chips]
            for ticks, seconds in zip(prices, route['prefix_s'], strict=True):
                self.assertAlmostEqual(float(ticks/HZ), seconds, places=10)
            cold = prices[0] + charges(wired, 'fw-wired')
            boot = charges(serial, 'serial', seed) + charges(serial, '3-fw')
            self.assertAlmostEqual(route['common_start_s'], float(cold/HZ), places=10)
            cells = [json.loads(wired.read(f'{k}/route{seed}.json'))
                     ['utilization']['TRELLIS_COMB']['used'] for k in chips]
            self.assertEqual(cells, result['cells'])
            self.assertLessEqual(max(cells), 2300)
            lines, limits = {}, {}
            for size in range(4):
                for chosen in combinations((1, 2, 3), size):
                    key = ''.join(map(str, chosen)) or 'none'
                    clock, service, octets, stream = 0, 0, 0, []
                    for g in range(4):
                        if g in chosen:
                            clock += prices[g]
                            octets += wired.getinfo(f'{chips[g]}/route{seed}.bit').file_size
                        seq = runs[g, max(i for i in (0, *chosen) if i <= g)]
                        stream.extend((t, v, clock+c) for t, v, c in seq if t in (2, 4, 5))
                        if g:
                            service += next(c for t, _, c in seq if t == 8) - seq[0][2]
                        clock += seq[-1][2]
                    self.assertEqual([e[:2] for e in stream], [e[:2] for e in outputs])
                    ticks = clock - sum(prices[i] for i in chosen) + LOAD
                    lines[key] = (ticks, size)
                    self.assertEqual(result['plans'][key],
                                     dict(builds=list(chosen), ticks=ticks, intermediate_service=service))
                    total = clock + prices[4] + LOAD
                    self.assertAlmostEqual(float(total/HZ), route['totals_s'][key], places=10)
                    if not chosen:
                        wait, wait_use, baseline = total, service, stream
                    else:
                        self.assertGreater(total, wait)
                        n = route['extra_batches_to_tie_or_beat'][key]
                        self.check_boundary(total, service, wait, wait_use, n)
                        limits[key] = n
                    if size == 3:
                        repeated = stream
                    flow = route['arrival'][key]
                    self.assertEqual(flow['ticks_saved'], lines['none'][0]-ticks)
                    self.assertEqual(octets, flow['extra_bytes'])
                    self.assertAlmostEqual(float((total-wait)/HZ), flow['extra_s'], places=10)
                    for rate in (1, 10, 100):
                        extra = float((total-wait)/HZ) + octets/(rate*10**6)
                        self.assertAlmostEqual(extra, flow['extra_with_transfer_s'][str(rate)], places=10)
                    self.assertEqual(flow['earlier'], sum(x[2] < y[2] for x, y in zip(stream, baseline)))
                    self.assertEqual(flow['earlier'], 0)
                    self.assertEqual(flow['same'], sum(x == y for x, y in zip(stream, baseline)))
                    self.assertEqual(flow['later'], sum(x[2] > y[2] for x, y in zip(stream, baseline)))
            self.assertEqual([k for k in limits if limits[k] == min(limits.values())], ['2'])
            self.assertEqual(route['extra_batches_to_tie_or_beat'], limits)
            self.assertEqual(set(lines), set(result['plans']))
            self.check_prices(lines, result['uniform_price'])
            self.assertEqual(schedules.envelope(lines), result['uniform_price'])
            leads = [boot+b[2]-cold-a[2] for a, b in zip(repeated, outputs, strict=True)]
            self.assertTrue(min(leads[:41]) > 0 > max(leads[41:]))
            observed = route['versus_programmable_cold']
            self.assertEqual((observed['repeated_first'], observed['once_first']), (41, 117))
            choices = [float(t/HZ) for t, (tag, _, _) in zip(leads, outputs) if tag == 5]
            for x, y in zip(choices, observed['lead_each_choice_s'], strict=True):
                self.assertAlmostEqual(x, y, places=10)
            serial_total = boot + rival[-1][2] + prices[4] + charges(wired, 'fw-wired') + LOAD
            self.assertAlmostEqual(float(serial_total/HZ), observed['programmable_final_s'], places=10)
            self.assertAlmostEqual(float((wait+cold)/HZ), observed['simple_final_s'], places=10)
            self.assertLess(wait+cold, serial_total)
            if seed == SEEDS[0]:
                self.check_continuous(wired, case, result, baseline, lines['none'][0])

    def check_continuous(self, wired, case, result, baseline, restarted):
        # Outside the eight schedules. Removing just the three restarts
        # keeps all payloads, saves 11,388 ticks per boundary, and leaves
        # the same terminal load. Neither G0 trajectory pays optional fees.
        one = trace(wired, f'fork-{case}-0-4-wired-00-00')
        single = [e for e in one if e[0] in (2, 4, 5)]
        self.assertEqual([e[:2] for e in single], [e[:2] for e in baseline])
        advance = [b[2]-a[2] for a, b in zip(single, baseline, strict=True)]
        self.assertEqual(advance, [11388*g for g in range(4) for _ in range(41-g)])
        saving = restarted - one[-1][2] - LOAD
        self.assertEqual(saving, 34164)
        self.assertEqual(result['continuous'], dict(
            ticks=one[-1][2]+LOAD, ticks_saved=saving, earlier=117, same=41,
            choice_lead_ticks=[d for d, e in zip(advance, single) if e[0] == 5]))
