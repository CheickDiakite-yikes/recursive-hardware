"""Challenge both definitions of the switching allowance and the new rate table."""
import json
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from journal.windows import decision, pressure, study
from journal.inputs import build


class NewInputs(TestCase):
    def test_complete_forecast(self):
        data=decision.collect()
        self.assertEqual(json.loads(decision.OUT.read_bytes()),data)
        for family,n,span in [('new',120,[43757,69256]),('earlier',20,[41953,70164])]:
            summary=data[family]['summary']
            self.assertEqual(summary['strict_range'],span)
            self.assertEqual(summary['temporary']['signs'],{'BWB':n})
            self.assertEqual(summary['all_changes']['signs'],{'WWWWB':n})
            for row in data[family]['rows'].values():
                self.assertEqual([s['paths'][int(s['margin']>0)] for s in row['temporary']],
                                 [['P1P3'],['PP23'],['P123']])
                self.assertEqual([s['paths'][int(s['margin']>0)] for s in row['all_changes']],
                                 [['PPP3'],['PP2P'],['PP23'],['PP23'],['P123']])

    def test_extra_prices(self):
        data=pressure.collect()
        self.assertEqual(json.loads(pressure.OUT.read_bytes()),data)
        self.assertEqual(data['previous']['swapped_cutoffs'],[339061,129574,24562])
        self.assertEqual(data['previous']['first_fee_ns'],599331610)
        self.assertEqual({b:len(v) for b,v in data['previous']['lost_witnesses'].items()},
                         {'5':0,'1':16})
        r=data['followup']
        self.assertEqual(r['first_fee_ns'],586443790)
        self.assertEqual(r['swapped_cutoffs'],[342129,131844,24591])
        self.assertEqual(set(r['common']['failed'].values()),{-24364160})
        self.assertEqual(set(k.split('-')[1] for k in r['independent']['failed']),{'8','11'})
        self.assertEqual(r['common']['exact_pair']['B1-8'],[71760,4975160000])

    def test_half_nanosecond_and_short_final_build(self):
        _,p,_=next(decision.samples(False))
        old=pressure.every_change(p)
        # One extra ns on every immediate build shifts the first tie by 0.5 ns.
        p.base={s:v+int(s[1]=='1') for s,v in p.base.items()}
        p.check_suffixes()
        self.assertEqual(2*pressure.every_change(p),2*old-1)
        # The pairing bound is not automatically attained under arbitrary prices.
        for seconds in (5,1):
            b=seconds*10**9
            p.base={s:v+(b-p.b[3])*int(s[3]=='3') for s,v in p.base.items()}
            p.b[3]=b
            p.check_suffixes()
            if seconds==5:
                self.assertEqual(2*pressure.every_change(p),2*old-1)
            else:
                with self.assertRaisesRegex(ValueError,'late witness'):
                    pressure.every_change(p)

    def test_first_eligible(self):
        rows=study.selection()
        data=json.loads((study.HERE/'results.json').read_bytes())
        self.assertEqual(data['selection'],rows)
        # Independent order check on every prior grid up to the last used row.
        buf=(build.HERE/'pendigits.xy').read_bytes()
        seen=set.union(*build.exclusions().values())
        selected=[]
        for i in range(rows['keep'][-1][0]):
            grid=build.raster(buf[i*16:i*16+16])
            if grid not in seen and i>=516:
                selected.append([i+1,f'{grid:016x}'])
            seen.add(grid)
        self.assertEqual(len(selected),1152)
        self.assertEqual(selected,rows['keep'])

    def test_missing_rate(self):
        raw=json.loads((study.HERE/'results.json').read_bytes())
        raw['rates']['pen_optical'][0].pop('1P')
        orig=Path.read_bytes
        with patch.object(Path,'read_bytes',lambda p:
                          json.dumps(raw).encode() if p==study.HERE/'results.json' else orig(p)):
            with self.assertRaisesRegex(ValueError,'rate coverage'):
                next(decision.samples(True))

    def test_fee_comparison_detects_unpaired_cost(self):
        _,p,_=next(decision.samples(True))
        p.base['P122']+=1
        with self.assertRaisesRegex(ValueError,'offsets'):
            pressure.every_change(p)

    def test_missing_first_switch(self):
        _,p,_=next(decision.samples(True))
        allowed=decision.budget(p,1,True)
        self.assertNotIn('PP23',allowed)
        self.assertEqual(allowed['P111'],0)
        self.assertTrue(all(sum(a!=b for a,b in zip(path,path[1:]))+c<=1
                            for path,c in allowed.items()))
