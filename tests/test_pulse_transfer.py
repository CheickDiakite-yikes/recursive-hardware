"""Withheld-data tests, independent bit pooling and falsification of the timing story."""
import unittest
from zipfile import ZipFile
import zlib

from pulse import isolate, transfer, noise
from pulse.archive import Archive
from pulse.check import verify
from pulse.build import FULL, LOCK, model, partition
from pulse.ledger import ledger


class Transfer(unittest.TestCase):
    def test_format(self):
        pixels = [b'0.0000']*256
        for i in [0,16,2,238,255]:
            pixels[i]=b'1.0000'
        labels=[b'0']*10
        labels[3]=b'1'
        self.assertEqual(transfer.decode(b' '.join(pixels+labels)), (1+(1<<63),3))
        labels[5]=b'1'
        with self.assertRaises(ValueError):
            transfer.decode(b' '.join(pixels+labels))

    def test_all_images_independent(self):
        from hashlib import sha256
        rows,c,w,s,h,conflicts=transfer.partition()
        raw=zlib.decompress(transfer.DATA.read_bytes())
        seen={}
        for row in raw.splitlines():
            fields=list(map(float,row.split()))
            # Sum the blocks as nested rows instead of indexing the flattened grid.
            grid=[fields[i:i+16] for i in range(0,256,16)]
            word=0
            for y in range(8):
                for x in range(8):
                    box=[line[2*x:2*x+2] for line in grid[2*y:2*y+2]]
                    word|=int(sum(map(sum,box))>=2)<<(y*8+x)
            seen.setdefault(word,fields[256:].index(1.0))
        self.assertEqual(dict(rows),seen)
        self.assertEqual((len(seen),len(h),conflicts),(1592,312,0))
        ranked=sorted(seen,key=lambda word:sha256(b'pulse-transfer-v1'+word.to_bytes(8,'little')).digest())
        self.assertEqual([x for x,y in sum(w,[])+sum(s,[])+h],ranked[640:])
        for label,center in enumerate(c):
            group=[x for x in ranked[:640] if seen[x]==label]
            for i in range(64):
                zeros=sum((x>>i)&1==0 for x in group)
                self.assertEqual(center>>i&1,zeros<=len(group)//2)

    def test_heldout_and_frozen_choice(self):
        results=transfer.review(transfer.BASE)
        self.assertEqual(results['choice_calibration'][1:],('scaled','3'))
        self.assertEqual(results['fixed_calibration'][1:],('small','0'))
        self.assertEqual(results['fixed_cycles']-results['chosen_cycles'],13622)
        self.assertEqual(results['hindsight'][0],results['fixed_cycles'])
        self.assertEqual(results['correct'],[230,223,212,210,211,213,230])
        self.assertFalse(results['passes_quality'] or results['passes_timing'])
        self.assertEqual(results['exact_pixels'],60)
        self.assertTrue(all(row[2]==row[-1] for row in results['predictions']))

    def test_relabel_policy(self):
        w,s,_=partition()
        with ZipFile(isolate.BUNDLE) as z:
            fw = z.read('scaled/guest.bin')
            log = z.read('scaled/sim.out').decode()
        args = (fw,None,FULL,w,s,model(),isolate.MODES,LOCK['limit_cycles'])
        verify(log,*args,shared_service=True)
        # Swap the fixed method and the switch, leaving all classifications correct.
        swapped=log.replace('M 0\n','M @\n').replace('M 3\n','M 0\n').replace('M @\n','M 3\n')
        with self.assertRaises(ValueError):
            verify(swapped,*args,shared_service=True)
        with self.assertRaises(ValueError):
            verify(log,*args)

    def test_control(self):
        data=noise.check()
        self.assertEqual({rec['saving'] for rec in data.values()},{13624})
        self.assertEqual(data['identical']['correct'],[128]*4)
        self.assertEqual(data['identical']['deleted'],list(range(4)))

    def test_archive_and_ledger(self):
        a=Archive('pulse/receipts.zip')
        masks,exact=a.replay()
        bill=ledger(a,masks)
        self.assertEqual(sum(len(x['arms']) for x in a.forks.values()),118)
        self.assertEqual(bill['static_cycles'],2468910)
        self.assertGreater(bill['static_three_seeds_s'],bill['static_s'])
        self.assertLess(bill['live_s'],bill['retained_s'])
        self.assertLess(bill['retained_cold_s'],bill['live_cold_s'])
        self.assertEqual(exact.bit_count(),35)
        a.meta['chain']['arms']['1']['cycles']-=1
        with self.assertRaises(ValueError):
            a.replay()
