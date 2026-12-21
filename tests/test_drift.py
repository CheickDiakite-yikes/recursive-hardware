import itertools, unittest
from pathlib import Path
from drift.data import synthetic, oracle, pack, filt
from drift.execute import check, config, ram_image
from drift.metrics import path, dispatch, cost, sequence
from drift.frontier import policy
from drift.remap import delayed
from drift.layout import slot
from drift.sweep import M,N
from drift.quick import short

class SensorTests(unittest.TestCase):
    def test_sensor_targets_are_separate(self):
        cases=[synthetic(33,0,0,p) for p in ('fit','test')]
        self.assertNotEqual(pack(cases[0]),pack(cases[1]))
        image=ram_image(b'x',cases[0],3)
        self.assertIn(pack(cases[0]),image)
        self.assertNotIn(pack(cases[1]),image)
        with self.assertRaises(ValueError):ram_image(b'x',cases[0][:-1],3)

    def test_exact_control(self):
        rows=[(i*19322273,0) for i in range(96)]
        def ref(x,s):
            bits=[(x>>i)&1 for i in range(32)]
            return sum((sum(bits[(i+j*s)%32] for j in (-1,0,1))>=2)<<i for i in range(32))
        for i in range(8):
            for x,_ in rows:self.assertEqual(ref(x,i*2+1),filt(i,x))
        self.assertEqual(oracle([(0,0)]*96)['race'],[0,1])
        self.assertNotIn('COUNT-SCREEN',short())

    def test_every_physical_slot(self):
        for k in M[1:]+N:
            s=int(k[1:])
            for j,t in enumerate(delayed(k)):
                p=slot(s,j)
                self.assertIn((s*(2*p+1))%32,[2*j+1,31-2*j])
                self.assertEqual(t,p%(4 if k.startswith('m') else 2))

    def test_exact_permutation_expectation(self):
        keys=['s2','m5','m11']
        sample=[dict(id=j,choice=j,cost=dict(s2=100+j,m5=120-3*j,m11=110+j,
            d=200,**{f'd{i}':160 for i in range(8)})) for j in range(6)]
        plan=dispatch(keys,'s2')
        values=[]
        for tail in itertools.permutations(sample[1:]):
            rows=[sample[0],*tail]
            schedule=path(rows,plan,'s2')
            self.assertEqual(schedule[0],'s2')
            self.assertEqual(schedule[1],plan[0])
            values.append(cost(rows,schedule))
        self.assertAlmostEqual(sequence(sample,keys,'s2')['expected'],sum(values)/len(values))

    def test_capacity_and_static_tie(self):
        hw={k:dict(cells=v) for k,v in [('d',2001),('s2',2200),('u',2272)]}
        fit={'d':500,'s2':300,'u':200}
        self.assertIsNone(policy(hw,fit,2000))
        self.assertEqual(policy(hw,fit,2271)['start'],'s2')
        self.assertEqual(dispatch(['s2','u'],'u'),['u']*8)

    def test_fail_closed(self):
        r=synthetic(33,1,1,'fit')
        with self.assertRaises(ValueError):check('M 0',b'',r,oracle(r),'s2',3,255)
        with self.assertRaises(ValueError):check('M 0',b'',r,oracle(r),'d3',2,1)

class Falsifications(unittest.TestCase):
    def test_broken_counter(self):
        from drift.count import audit
        from drift.chisel import realize
        text=realize('101')
        bad=text.replace("{1'b0,v[1]}","{1'b0,v[0]}")
        self.assertNotEqual(bad,text)
        with self.assertRaisesRegex(ValueError,'population count'):audit(bad)

    def test_wrong_issued_operand(self):
        from drift.audit import Bundle,ROOT,struct
        arc=Bundle(ROOT/'trials.zip')
        key='s52001-03/'
        obs=list(struct.iter_unpack('<II',arc.raw(key+'pairs.bin')))
        text=arc.raw(key+'d5/m2.out').decode()
        ops=bytearray(arc.raw(key+'d5/m2.ops'))
        ops[16]^=1
        with self.assertRaisesRegex(ValueError,'operand'):
            check(text,ops,obs,oracle(obs),'d5',2,32)
        arc.close()

    def test_isolated_center_term(self):
        from drift.diagnostic import risk_formula
        # Noisy isolated center. A high-quality neighbor pair can be jointly wrong.
        self.assertEqual(risk_formula(0,1,1),90692)
