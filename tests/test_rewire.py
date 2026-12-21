"""Adversarial checks against the archived hardware fork and capacity claims."""
import json, tempfile,unittest
from pathlib import Path
from rewire.archive import Archive
from rewire.study import BASE
from rewire.model import child
from rewire.verify import verify
from rewire.capacity import compute,product_mask
from rewire.dual_audit import cardinality
from rewire.screen import check_host
from rewire.unused import cases,matches
from rewire.probe_audit import wilson
from rewire.retries import tallies
from itertools import combinations


class TestRewrite(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a=Archive()
        cls.fw=cls.a.read('fw/try0/guest.bin')
        cls.t=cls.a.json('l2g2w/try0/input.json')
        cls.lines=cls.a.read('l2g2w/try0/sim.out').decode().splitlines()

    def test_counts(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            (d/'l2g2w').mkdir()
            for k in ('stop2.json','l2g2w/complete.json'):(d/k).write_bytes(self.a.read(k))
            data=compute(d)
            self.assertEqual(json.loads(json.dumps(data)),json.loads((BASE/'capacity.json').read_text()))
            self.assertEqual(sum(z['factorizations'] for z in data['exhaustive']),33032)
        a=self.a.json('stop2.json')['rows']
        self.assertEqual(check_host(a),6)
        self.assertEqual(cardinality(a,range(32)),6)
        with self.assertRaises(ValueError):check_host([1<<i for i in range(32)])

    def test_projection_can_split(self):
        # Legal masks, twelve fixed probes. The extra vertices are isolated.
        a=(2,1)+(0,)*30
        pad=0xffff0000
        b=product_mask(a,pad|2)
        rows=[0]+list(range(2,13))
        def visible(a,m):return [child(a,m)[i] for i in rows]
        self.assertEqual(visible(a,pad),visible(a,pad|1))
        self.assertNotEqual(visible(b,pad),visible(b,pad|1))

    def test_new_output_can_appear(self):
        pad=0xffff0000
        a=(0,3,6)+(0,)*29
        b=product_mask(a,pad|6)
        before={product_mask(a,pad|m) for m in range(8)}
        after={product_mask(b,pad|m) for m in range(8)}
        self.assertLessEqual(len(after),len(before))
        self.assertIn((0,0,7)+(0,)*29,after-before)

    def test_credit_requires_evidence(self):
        d=verify(self.t,self.fw,'\n'.join(self.lines),400000)
        self.assertEqual(d['next'],self.a.json('stop2.json')['rows'])
        self.assertEqual(d['stats']['1']['ops'],[0]*3)
        for tag,n in [('R ',7),('R ',8),('E 6 ',2),('E 5 ',2),('Z ',1),('Z ',3)]:
            with self.subTest(field=(tag,n)):
                lines=self.lines.copy()
                i=next(i for i,s in enumerate(lines) if s.startswith(tag))
                row=lines[i].split()
                row[n]=str(int(row[n])^1)
                lines[i]=' '.join(row)
                with self.assertRaises(ValueError):verify(self.t,self.fw,'\n'.join(lines),400000)
        with self.assertRaises(ValueError):verify(self.t,self.fw,'\n'.join(self.lines),1000)
        with self.assertRaises(ValueError):verify(self.t,self.fw,'\n'.join(s for s in self.lines if not s.startswith('R ')),400000)

    def test_observation_limit(self):
        _,(a,b,_)=next(cases())
        self.assertEqual(matches(a),[3,96])
        self.assertEqual(matches(b),[96])
        self.assertEqual(a['jobs'][-1]['order'],b['jobs'][-1]['order'])
        self.assertEqual(a['jobs'][-1]['reference'],b['jobs'][-1]['reference'])
        self.assertEqual(a['jobs'][-1]['examples'],b['jobs'][-1]['examples'])

    def test_subset_count_against_direct_enumeration(self):
        # Some inputs repeat the same split. Include one constant input.
        graphs=[sum(v<<(32*j) for j,v in enumerate((a,b,a,c,0,a+b+c)))
                for a in range(2) for b in range(2) for c in range(3)]
        for size in range(1,7):
            for target in range(2,14):
                def enough(indices):
                    return len({tuple(g>>(32*j)&0xffffffff for j in indices) for g in graphs})>=target
                exact=sum(enough(js) for js in combinations(range(6),size))
                self.assertEqual(tallies(graphs,6,size,target),exact)

    def test_complete_success_is_uncertain(self):
        p,lo,hi=wilson(33,33)
        self.assertAlmostEqual(p,hi)
        self.assertLess(lo,.90)
