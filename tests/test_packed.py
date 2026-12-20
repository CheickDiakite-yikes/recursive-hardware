import copy,json,random,struct,subprocess,tempfile,unittest
from pathlib import Path

from ring.measure import expected_events
from ring.rules.oracle import GROUPS,teacher,target,independent_scores,truth
from ring.packed.backend import pack,payload,generate,score
from ring.packed.tasks import manifest
from ring.infer import primary

class Packed(unittest.TestCase):
    def test_interleaved(self):
        for k in range(4):
            for i in range(8):
                xs=[0]*4
                xs[k]=1<<i
                self.assertEqual(pack(xs),1<<(4*i+k))
        with self.assertRaises(ValueError):pack([1,1,1,1,1])
        t=truth([149,11],3)
        p=payload(t,3)
        self.assertEqual(len(p),48)
        self.assertEqual(struct.unpack('<12I',p),(3,*(pack([t[x] for x in xs]) for w,xs in GROUPS)))
        with self.assertRaises(ValueError):payload(t+bytes([11]),3)

    def test_native_exact(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            seq=teacher(42)
            for j,depth in enumerate([13,4,4]):
                known=seq[:j]
                t=target(seq[:j+1],depth,42+100*(j+1))
                (d/'bank.h').write_text(generate(known))
                subprocess.run(['cc','-std=c11','-O3','-DNATIVE','-DSCREEN','-I'+str(d),
                                'ring/packed/search.c','-o',d/'test'],check=True,timeout=30)
                output=subprocess.check_output([d/'test','0'],input=payload(t,depth),timeout=4)
                rows=[list(map(int,s.split())) for s in output.splitlines()]
                o=score(t,known,depth,'swar-screen')
                self.assertEqual(rows,[[1,0]]+expected_events(o))
                self.assertEqual(o['scores'],independent_scores(t,known,depth))
                self.assertEqual(o['id'],o['scores'].index(min(o['scores'])))

    def test_duplicate_split(self):
        cfg=json.loads(Path('ring/protocol/dry.json').read_text())
        cfg['lineages']=[11]
        cfg['validation_depths']=[4,4]
        cfg['noise_pct']=0
        # Distinct teacher rules still make different maps, force an actual duplicate.
        from unittest.mock import patch
        with patch('ring.packed.tasks.target',return_value=bytes(256)):
            with self.assertRaisesRegex(ValueError,'duplicate'):manifest(cfg)

    def test_pair(self):
        cfg=dict(lineages=[1],budgets=[900,500],depths=[13,4],draws=80,bootstrap_seed=4,practical=.04)
        a=dict(seed=1,stage=0,proposal=13,eligible=True)
        b=dict(seed=1,stage=1,prefix=[13],budget=500,prior_ok=True,local_ok=True,eligible=True,
               issued=14,groups=1,latest_disabled_ops=0,cycles_on=440,cycles_off=550,C_on=440,C_off=500,
               success_on=True,success_off=False,bank_success=True,effect=.12)
        self.assertEqual(primary([a,b],cfg)['ci'],[.12,.12])
        for k,v in [('C_off',550),('effect',0),('latest_disabled_ops',1),('issued',0),('prior_ok',False)]:
            with self.assertRaises(ValueError):primary([a,{**b,k:v}],cfg)
        with self.assertRaises(ValueError):primary([a,b,b],cfg)
        with self.assertRaises(KeyError):primary([a],cfg)
        both={**b,'C_on':500,'success_on':False,'effect':0,'local_ok':False,'eligible':False,'bank_success':False}
        self.assertEqual(primary([a,both],cfg)['both_fail'],1)
