import json
import random
import unittest
from itertools import combinations, permutations
from bridge.check import complete, certify, cost_fn, initial
from bridge.codec import encode, decode
from bridge.exact import solve
from bridge.maps import HERE, designs, parse
from bridge.pins import permute
from bridge.verify import six
from bridge.cec import replace


class Bridge(unittest.TestCase):
    def test_four_letter_trap(self):
        block=[b"ABCD"]*7+[b"ABCE"]*7+[b"FGHI"]*5+[b"FGHJ"]*5
        s,_,_,trace=solve(block,2)
        self.assertEqual((s["start"],s["optimum"],s["radius"],s["barrier"]),(54,48,2,1))
        self.assertEqual([x[0] for x in trace],[54,55,48])

    def test_pressure(self):
        # The full set of dominated and shared stamps supplies an independent oracle.
        rng=random.Random(210626)
        pool=[bytes(w) for w in permutations(range(4))]+[bytes([x])*4 for x in range(4)]
        for _ in range(32):
            words=rng.sample(pool,5)
            block=[w for w in words for _ in range(rng.randrange(1,6))]
            fast=solve(block,2)[0]
            curve=complete(block,2)["minimum_by_distance"]
            self.assertEqual(min(curve),fast["optimum"])
            self.assertEqual(next((r for r,v in enumerate(curve) if v<curve[0]),None),fast["radius"])

    def test_tie(self):
        block=[b"AABB",b"BBAA",b"AACC",b"CCAA",b"BBCC",b"DEFG",b"HIJK"]
        result=solve(block,5)[0]
        self.assertEqual((result["radius"],result["barrier"]),(5,0))

    def test_six(self):
        self.assertEqual(six()["subsets"],3003)

    def test_encoding(self):
        ws=[b"ABCD"]*16
        bits=encode(ws,[ws[0]],16)
        self.assertEqual(decode(bits),ws)
        with self.assertRaises(ValueError):
            decode(bits[:-1])
        with self.assertRaises(ValueError):
            decode(bits[:137]+"111111111"+bits[146:])
        with self.assertRaises(ValueError):
            encode(ws,[ws[0]],15)
        self.assertEqual(decode(encode(ws,[],64)),ws)

    def test_challenge(self):
        seq=dict(designs())["bar"][416:448]
        block=[w for width,w in seq]
        r,_,_,trace=solve(block)
        certificate=certify(block,trace)
        self.assertEqual((r["support"],r["radius"],r["barrier"]),(2,2,3))
        self.assertEqual(certificate["component"],7)
        trace[1]=(64,trace[1][1])
        with self.assertRaises(ValueError):
            certify(block,trace)

    def test_reversal(self):
        for p in permutations(range(5)):
            word=b"\x71\x86\xff\x03"
            inv=tuple(p.index(i) for i in range(5))
            self.assertEqual(permute(permute(word,p),inv),word)

    def test_multiline_and_off_cubes(self):
        text=".model m\n.names a b "+chr(92)+"\n z\n11 0\n.end\n"
        data={"modules":{"m":{"netnames":{s:{"bits":[i]} for i,s in enumerate("abz",2)},
               "cells":{"u":{"type":"$lut","connections":{"A":[2,3],"Y":[4]},
                              "parameters":{"LUT":"0111"}}}}}}
        cells,counts=parse(text,data)
        self.assertEqual(cells,b"\x02wwww")
        self.assertIn("00 1",replace(text,[(2,cells[1:])]))
        with self.assertRaises(ValueError):
            parse(text.replace("11 0","11 1"),data)

    def test_signed_cone_and_fault(self):
        from bridge.cuts import prove
        aig=b"aig 3 2 0 1 1\n6\n"+bytes([2,2])+b"i0 a\ni1 b\no0 c\nc\n"
        blif=".model m\n.inputs a b\n.outputs c\n.names a b c\n11 1\n.end\n"
        self.assertEqual(prove(aig,blif)["outputs"],1)
        with self.assertRaises(ValueError):
            prove(aig,blif.replace("11 1","11 0"))
        with self.assertRaises(ValueError):
            prove(aig,blif.replace("11 1","10 1"))

    def test_one_spare(self):
        from bridge.stage import check, plan
        data=[b"ABCD"]*7+[b"ABCE"]*7+[b"FGHI"]*5+[b"FGHJ"]*5
        tour=check(data,48,[b"ABC",b"FGH"])
        self.assertEqual([cost for cost,_ in tour],[54,54,41,48])
        # Exercise every order of four tied slots, with a complete replacement.
        data=[b"AABB",b"BBAA",b"AACC",b"CCAA",b"BBCC",b"DEFG",b"HIJK"]
        start=frozenset(data[:4])
        goal=frozenset([b"AA",b"BB",b"CC",b"DEFG"])
        price=cost_fn(data)
        for order in permutations(data[:4]):
            path=plan(list(order)+data[4:],start,goal)
            self.assertEqual((len(path),path[-1]),(6,goal))
            self.assertLessEqual(max(map(price,path)),price(start))

    def test_packed(self):
        from bridge.frames import records
        from bridge.packed import search
        packets,rows=records()
        self.assertEqual(rows[0][-1],[695,623,668,677])
        self.assertEqual(len(packets["direct"]),37)
        self.assertTrue(packets["five"][1][0].startswith("111"))
        block=[w for width,w in dict(designs())["bar"][416:448]]
        self.assertEqual(search(block)["status"],"open")

    def test_header(self):
        from bridge.compare import stable
        head=b'# Benchmark "bar" written by ABC on Mon Dec 21 17:30:55 2026\n'
        network=head+b".model bar\n"
        self.assertEqual(stable(network),stable(network.replace(b"17:30",b"17:31")))
        self.assertNotEqual(stable(network),stable(network+b".end\n"))
        with self.assertRaises(ValueError):
            stable(b"unverified line\n"+network)

    def test_three_changes_needs_only_two_thirds_of_total(self):
        from bridge.stage import plan
        from bridge.codec import tokens
        old=[b"AABB", b"BBCC", b"CCAA"]
        external=[b"AAXY", b"BBXY", b"CCXY"]
        target=[b"AA", b"BB", b"CC"]
        start,goal=frozenset(old),frozenset(target)
        data=(old+external)*2
        price=cost_fn(data)
        self.assertEqual(price(start),price(goal))
        b=sum(2*(4-len(tokens(w,target))) for w in external)
        a=6
        d=2*(len(tokens(old[0],target))-1)
        self.assertEqual((a,d,b,b+a-d),(6,2,6,10))
        self.assertLess(b+a-d,2*a)
        self.assertGreaterEqual(2*(b+a-d),3*a)
        tour=plan(data,start,goal)
        self.assertEqual(tour[-1],goal)
        self.assertLessEqual(max(map(price,tour)),price(start))
