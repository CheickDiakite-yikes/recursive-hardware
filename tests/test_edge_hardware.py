"""Independent bit-pair checks for generated layer circuits, no CAD dependencies."""
import json
import random
import re
import unittest
from unittest.mock import Mock

from edgepulse.hardware import _layer, _score, _vectors, prove, rtl


def witness(kind):
    fields = dict(op=43,a=0xffffffff,b=0xffffffff,z=0,
                  reference=64 if kind=='wired' else 64<<24)
    return {'signal':[{'name':k,'data':[f'{v:032b}']} for k,v in fields.items()] +
            [{'name':k,'wave':'14'} for k in ('valid','resetn')]}


def port(waves):
    obj = Mock()
    obj.read_text.return_value = json.dumps(waves)
    return obj


def wiring(source,mode):
    """Follow the literal connections through pre-count muxes."""
    pins = {'b': list(range(32))}

    def resolve(expr):
        if expr in pins:
            return pins[expr]
        refs = re.findall(r'(b|swap\d)\[(\d+)\]',expr)
        return [pins[name][int(i)] for name,i in reversed(refs)]

    for name,bit,yes,no in re.findall(
            r'(swap\d) = k\[(\d)\] \? (.*?) : (.*?);',source):
        pins[name] = resolve(yes if mode>>int(bit)&1 else no)
    return {int(field):resolve(expr)
            for field,expr in re.findall(r'x(\d) = a \^ (.*?);',source)}


class TestEdgeHardware(unittest.TestCase):
    def test_bad_parameters(self):
        for kind,mask in [('tile',1),('bank',64),('unknown',0),('wired',True),
                          ('wired',-1),('wired',256),('wired',None)]:
            with self.subTest(kind=kind,mask=mask), self.assertRaises(ValueError):
                rtl(kind,mask)

    def test_all_wired_masks(self):
        for mask in range(256):
            source = rtl('wired',mask)
            layers = [j for j in range(8) if mask>>j&1]
            self.assertEqual(wiring(source,0),
                             {j:[i^j for i in range(32)] for j in layers})
            terms = re.search(r'wire \[8:0\] extra = (.*);',source).group(1)
            self.assertEqual(list(map(int,re.findall(r'e(\d)',terms))),layers)
            self.assertEqual(_score('wired',mask,0,0xffffffff,0),32*(1+len(layers)))
            self.assertEqual(_score('wired',mask,2,0xffffffff,0xffffffff),64)

    def test_packed_permutations_and_fields(self):
        for kind,width in (('bank',4),('tile',2)):
            source = rtl(kind)
            for mode in range(8//width):
                edges = wiring(source,mode)
                self.assertEqual(len(edges),width)
                for slot in range(width):
                    layer = mode*width + slot
                    self.assertEqual(edges[slot],[i^layer for i in range(32)])
                    # Exactly one layer cancels two isolated mismatches.
                    z = _score(kind,0,mode,1,1<<layer)
                    self.assertEqual(z>>24,2)
                    if width==2:
                        self.assertEqual((z>>12)&4095,0)
                    for j in range(width):
                        self.assertEqual(z>>(6*j)&63,0 if j==slot else 2)
                full = _score(kind,0,mode,0,0xffffffff)
                self.assertEqual(full,(32<<24)+sum(32<<(6*j) for j in range(width)))

    def test_swar_against_individual_bit_pairs(self):
        rng = random.Random(181)
        for _ in range(160):
            a,b = rng.getrandbits(32),rng.getrandbits(32)
            for j in range(8):
                expected = sum(((a>>i)^(b>>(i^j)))&1 for i in range(32))
                self.assertEqual(_layer(a,b,j),expected)

    def test_replay_and_mode_sweep(self):
        for kind,allowed in [('wired',[0,2]),('bank',[0,1]),('tile',[0,1,2,3])]:
            waves = witness(kind)
            rows = _vectors(kind,0,port(waves))
            self.assertTrue(all(len(row)==33 for row in rows))
            self.assertEqual(sum(int(row[0],16)&1 for row in rows),1)
            tail = rows[-128:]
            self.assertEqual([int(row[1:9],16)>>25 for row in tail],list(range(128)))
            self.assertEqual([k for k,r in enumerate(tail) if int(r[0],16)&2],allowed)
            for name in ('a','b','reference','op'):
                bad = witness(kind)
                next(s for s in bad['signal'] if s['name']==name)['data'][0] = '0'
                with self.assertRaisesRegex(ValueError,'lost carry'):
                    _vectors(kind,0,port(bad))

    def test_wrong_design_blocks_proof(self):
        run = Mock()
        run.d.__truediv__ = Mock(return_value=Mock())
        (run.d/'extension.v').read_text.return_value = rtl('wired',8)
        with self.assertRaisesRegex(ValueError,'wrong extension'):
            prove(run,'wired',16)
        run.call.assert_not_called()
