"""Independent adversarial checks on the certificate logic and examples."""
from itertools import combinations, product, permutations
from fractions import Fraction
from math import comb
from collections import Counter
import json
import lzma
import random
import unittest

from eighth.check import case, verify, impossible, orbit, HERE
from eighth.census import solve
from bridge.check import cost_fn, candidates
from eighth.ties import overlap
from eighth.optimum import optimum
from eighth.reprice import verify as reprice
from eighth.moves import rule_out_shorter, shortcut
from eighth.orders import count
from eighth.referee import verify as second_check, inconsistent
from eighth.six_letters import catalog, check_path, ROUTES
from eighth.ties import inputs
from eighth.bytespace import payload
from bridge.check import initial
from eighth.witness import E, V, EXAMPLES, instance, evaluate, expand
from seven.coverage import solve as cover


class Eighth(unittest.TestCase):
    def setUp(self):
        with lzma.open(HERE/'proof.jsonl.xz') as f:
            self.line = next(f)
        self.edges, self.states, self.rules = json.loads(self.line)

    def test_one_orbit_is_not_universal(self):
        self.assertEqual(case(self.edges,self.states,self.rules), (1,5,0))
        self.assertEqual(orbit(self.edges)[1], 7)
        with self.assertRaisesRegex(ValueError, 'incomplete'):
            verify([self.line])
        with self.assertRaisesRegex(ValueError, 'duplicate orbit'):
            verify([self.line, self.line])

    def test_prefixes(self):
        for s, reason in [(259, 'row prefix'), (133,'column prefix'), (134,'missing endpoint')]:
            with self.assertRaisesRegex(ValueError, reason):
                case(self.edges,[s]+self.states[1:],self.rules)

    def test_illegal_edges_and_terms(self):
        with self.assertRaisesRegex(ValueError, 'repeated pair'):
            case([[0,1]]*2+self.edges[2:],self.states,self.rules)
        for x in (0, True, -1, 1.0):
            with self.assertRaisesRegex(ValueError, 'bad term'):
                case(self.edges,self.states,[[[0,x]]])
        with self.assertRaisesRegex(ValueError, 'uncovered'):
            case(self.edges,self.states,self.rules[1:])
        with lzma.open(HERE/'proof.jsonl.xz') as f:
            next(f)
            e, s, _ = json.loads(next(f))
        with self.assertRaisesRegex(ValueError, 'invalid inequality'):
            case(e,s,[[[0,1]]])

    def test_refutation_versus_enumeration(self):
        rng = random.Random(7143)
        for n in range(1,9):
            def random_family():
                return [rng.sample(range(n), rng.randint(1,n)) for _ in range(rng.randrange(16))]
            for _ in range(80):
                p,q = random_family(), random_family()
                feasible = any(all(any(x[j] for j in clause) for clause in p) and
                               all(not all(x[j] for j in clause) for clause in q)
                               for x in product([0,1], repeat=n))
                self.assertEqual(impossible(p,q,n), not feasible)

    def test_seven_needs_a_missing_endpoint(self):
        # K4 + a disjoint edge. Credit only on the seventh (unused) column.
        # The first removal cannot have both ends and any credit at once.
        edges = [*combinations(range(4),2),(4,5)]
        self.assertTrue(all(not (6 in pair and set(e) <= set(pair))
                            for pair in combinations(range(7),2) for e in edges))

    def test_leaf_does_not_allow_balanced_split(self):
        edges = [*combinations(range(4),2),(0,4)]
        b = [3,3,3,3,15,21,22]
        best = min(sum(sorted(10*(3-(i in s)-(j in s)) for i,j in edges)[:t])
                   - sum(b[j] for j in s) for t in range(1,7)
                   for s in combinations(range(7), t))
        self.assertEqual(best,5)

    def test_restricted_route_false_alarm(self):
        # A real-arithmetic solver suggested these values under an incomplete
        # move restriction. Unrestricted coverage admits a safe path.
        d = [17332,8840,17452,17276,8702,17300,8646,17292]
        b = [26520,25860,0,0,96]+[97363]*3
        rows = [(3*w,V.index(x),V.index(y)) for (x,y),w in zip(E,d)]
        result = cover(rows,b)
        self.assertEqual(result['better'],35)
        self.assertEqual(result['floors'][1], result['start'])

    def test_both_examples_by_independent_census(self):
        for args in EXAMPLES:
            words,start,target = instance(*args)
            block = [word.encode() for word,n in words.items() for _ in range(n)]
            row = solve(block,8)
            self.assertEqual((row['status'],row['radius']),('more',8))
            self.assertEqual(set(row['target'].split()), {w.encode().hex() for w in target})

    def test_best_can_have_a_second_improvement(self):
        # The unique best projected box survives, but one private word
        # shortened to three letters still yields a four-press gain.
        words, start, target = instance(21, 14, [12]*5)
        cost = cost_fn([w for w, c in words.items() for _ in range(c)])
        self.assertEqual(cost(start)-cost(target),18)
        self.assertEqual(cost(start)-cost(target-{'abcd'}|{'abc'}),4)
        with self.assertRaisesRegex(ValueError, 'private fragment'):
            evaluate(21,14,[12]*5)
        with self.assertRaisesRegex(ValueError, 'second projected'):
            evaluate(21,14,[13]*5)

    def test_ties_against_every_dictionary(self):
        for v in ([1,1,1,1], [2,1,1,1], [3,2,2,2], [5,5,3,1]):
            block = [w for w,c in zip([b'AAAA',b'AAAB',b'ABAB',b'BABA'],v) for _ in range(c)]
            price = cost_fn(block)
            for k in (2,3):
                stock = list(map(frozenset,combinations(set(block),k)))
                s = min(map(price,stock))
                starts = [a for a in stock if price(a)==s]
                boxes = list(map(frozenset,combinations(candidates(block),k)))
                best = min(map(price,boxes))
                obs = Counter(min(len(a-b) for a in starts) for b in boxes if price(b)==best)
                self.assertEqual(optimum(block,k)[0],best)
                hist, _, num = overlap(block,k,best)
                self.assertEqual((hist,num),(obs,len(starts)))

    def test_circuit_check_rejects_tampering(self):
        x = [b'ABCD']*7+[b'ABCE']*7+[b'FGHI']*5+[b'FGHJ']*5
        result = solve(x,2)
        self.assertEqual(result['status'],'one')
        reprice(x,2,result)
        result['trace'][1][0] -= 1
        with self.assertRaisesRegex(ValueError,'trace price'):
            reprice(x,2,result)

    def test_shorter_route_is_detected(self):
        # The whole-word start covers only one AAB prefix.
        x = [b'AABC', b'AABD', b'AABE']
        start = initial(x, 1)
        self.assertEqual(rule_out_shorter(x, start, 1), [1])
        with self.assertRaisesRegex(ValueError, 'earlier saving at depth 1'):
            rule_out_shorter(x, start, 2)

    def test_three_move_shortcut(self):
        x = [b'ABCD']*7 + [b'ABCE']*7 + [b'FGHI']*5 + [b'FGHJ']*5
        start = initial(x, 2)
        row = solve(x, 2)
        self.assertEqual(row['radius'], 2)
        bills = shortcut(x, start, row)['bills']
        self.assertEqual(len(bills), 4)
        self.assertLess(bills[-1], bills[0])
        self.assertEqual(rule_out_shorter(x, start, 3), [1,0,0])

    def test_referee_verifier_rejects_bad_proofs(self):
        self.assertEqual(second_check(self.edges,self.states,self.rules), 1)
        with self.assertRaises(ValueError):
            second_check(self.edges,self.states,self.rules[1:])
        with self.assertRaises(ValueError):
            second_check(self.edges,[259]+self.states[1:],self.rules)
        self.assertTrue(inconsistent([{1,2},{-1},{-2}]))
        self.assertFalse(inconsistent([{1,2},{-1}]))

    def test_six_letter_capacity_matters(self):
        ids,_ = catalog()
        with self.assertRaisesRegex(ValueError,'too many entries'):
            check_path(ids, lambda _: 0, 1, ROUTES[2])

    def test_count_every_swap_order(self):
        block = [b'ABCD']*7+[b'ABCE']*7+[b'FGHI']*5+[b'FGHJ']*5+[b'ABAB']*4
        start = initial(block,3)
        dest = frozenset([b'ABC',b'FGH',b'AB'])
        price = cost_fn(block)
        observed = Counter()
        for left,right in product(permutations(start),permutations(dest)):
            live = start
            bills = [price(start)]
            for a,b in zip(left,right):
                live = live-{a}|{b}
                bills.append(price(live))
            observed['total']+=1
            observed['safe']+=max(bills)==bills[0]
            observed['nonincreasing']+=all(x>=y for x,y in zip(bills,bills[1:]))
            observed['strict']+=all(x>y for x,y in zip(bills,bills[1:]))
        data = count(block,start,dest)
        self.assertEqual(observed, {k:data[k] for k in observed})

    def test_order_obstruction_by_hand(self):
        cases = json.loads((HERE/'orders.json').read_text())['paths']
        adverse = [r for r in cases if r['total']!=r['safe']]
        self.assertEqual([r['case'] for r in adverse], [['mem_ctrl',32,8,75]])
        bad = sum(Fraction(7-t,42)*Fraction(comb(4,t),comb(7,t)) for t in range(1,5))
        self.assertEqual(bad, Fraction(9,70))
        self.assertEqual(bad, 1-Fraction(adverse[0]['safe'], adverse[0]['total']))

    def test_strict_detour(self):
        block = next(b for k,b in inputs() if k==['mem_ctrl',32,8,129])
        price = cost_fn(block)
        start = initial(block,8)
        for old in start:
            detour = start-{old}|{bytes.fromhex('ff0000')}
            after = start-{old}|{bytes(2)}
            self.assertEqual([price(s) for s in [start,detour,after]], [104,103,100])

    def test_small_static_box(self):
        job = json.loads((HERE/'examples.json').read_text())[-1]
        block = [w for w,n in job['words'].items() for _ in range(n)]
        static = frozenset(job['old'])-{'AACC','AADD'}|{'AA','CC','efgh','abc'}
        self.assertEqual((payload(static),cost_fn(block)(static)), (35,802))
        price = cost_fn(block)
        for path,peak in zip(job['paths'], [32,34,36], strict=True):
            box = frozenset(job['old'])
            bills, sizes = [price(box)],[payload(box)]
            for move in path['steps'].split():
                a,b = map(expand,move.split('/'))
                box = box - {a}
                if b:
                    box |= {b}
                bills.append(price(box))
                sizes.append(payload(box))
            self.assertEqual(box,frozenset(job['target']))
            self.assertEqual(bills,path['bills'])
            self.assertEqual(max(sizes),peak)

    def test_ninth_stamp_before_tenth(self):
        # Independent minimum over every box by bytes and slots. Fix the
        # shared stamps, then all other decisions belong to single words.
        job = json.loads((HERE/'examples.json').read_text())[-1]
        for pair in [None,*job['shared']]:
            chosen = frozenset([pair]) if pair else frozenset()
            table = {(payload(chosen),len(chosen)):0}
            for word,n in job['words'].items():
                cost = cost_fn([word]*n)
                local = set(candidates([word]))-set(job['shared'])
                nxt = {}
                for k in range(len(local)+1):
                    for sub in combinations(local,k):
                        extra = payload(sub)
                        price = cost(chosen.union(sub))
                        for (size,num),bill in table.items():
                            key = size+extra,num+k
                            if key[0]<=33:
                                nxt[key] = min(nxt.get(key,10**6),bill+price)
                table = nxt
            self.assertGreaterEqual(min(v for (b,m),v in table.items() if m==9),858)
            self.assertGreaterEqual(min(v for (b,m),v in table.items() if b<=32),852)
