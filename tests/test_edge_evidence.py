"""Negative evidence tests on real snapshots. Never write to the original bundles."""

import unittest
from zipfile import ZipFile
from edgepulse import audit, probes, serial_run


class EvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a = audit.Archive(audit.BUNDLE)

    def test_negative_generation_bill(self):
        key='wired-04'
        m=self.a.meta[key]
        before=m['generate_ns']
        try:
            for bad in (None,False,-100000000000,0):
                m['generate_ns']=bad
                with self.assertRaisesRegex(ValueError,'generation time'):
                    audit.circuit(self.a,key)
        finally:
            m['generate_ns']=before

    def test_checkpoint_substitution(self):
        key='fork-optical-1-1-wired-04-04'
        files=self.a.data[key]
        original=files['state']
        audit.validate_fork(self.a,key)
        try:
            files['state']=bytes(len(original))
            with self.assertRaisesRegex(ValueError,'image or command'):
                audit.validate_fork(self.a,key)
        finally:
            files['state']=original

    def test_cell_count_must_match_route(self):
        key='split-00'
        row=self.a.meta[key]['routes'][0]
        before=row['TRELLIS_COMB']
        try:
            row['TRELLIS_COMB']-=1
            with self.assertRaisesRegex(ValueError,'placement metadata'):
                audit.circuit(self.a,key)
        finally:
            row['TRELLIS_COMB']=before

    def test_return_is_required_after_one_wait(self):
        with ZipFile('edgepulse/serial.zip') as z:
            raw=z.read('3-optical/sim.out').decode().splitlines()
            fw=z.read('3-fw/guest.bin')
        start=raw.index('M 0')
        i=next(i for i,x in enumerate(raw) if i>start and x.startswith('R ') and x.endswith(' 1'))
        raw[i]=raw[i][:-1]+'0'
        with self.assertRaisesRegex(ValueError,'serial response or wait'):
            serial_run.check('\n'.join(raw),fw,'optical',3)

    def test_query_recovery_and_rejection(self):
        self.assertEqual(probes.certify()['pair_sum_cases'],24310)
        s=list(probes.signature()[39])
        for i in range(4):
            damaged=s.copy()
            damaged[i]^=255
            self.assertEqual(probes.decode(damaged),39)
        for bad in [s[:3],s+[-1],[256,0,0,0],[0,0,0,0]]:
            with self.assertRaises(ValueError):
                probes.decode(bad)
