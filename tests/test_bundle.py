"""Fail-closed archive checks exercised on an in-memory view, leaving the ZIP intact."""
import unittest
from unittest.mock import patch
from ring.results.audit import Archive,verify_bundle,audit
from ring.results.archive import Reference
from ring.packed.backend import check_log

class EvidenceFailures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a=Archive('ring/evidence/study.zip')
    @classmethod
    def tearDownClass(cls):
        cls.a.z.close()

    def test_missing_claimed_file(self):
        a=self.a
        k=a.keys[0]+'/events.jsonl'
        with patch.dict(a.z.NameToInfo):
            del a.z.NameToInfo[k]
            with self.assertRaisesRegex(ValueError,'missing archive member'):verify_bundle(a)

    def test_unresolved_proof(self):
        a=self.a
        get=a.raw
        with patch.object(a,'raw',side_effect=lambda k:b'unknown' if k.endswith('proof.out') else get(k)):
            with self.assertRaisesRegex(ValueError,'unresolved proof'):verify_bundle(a)

    def test_incorrect_verifier_cannot_certify_tie(self):
        a=self.a
        key='p10008/g1/search/'
        oracle=a.get(key+'oracle.json')
        self.assertEqual(oracle['runner_up'],oracle['loss'])
        oracle['runner_up']+=1
        # The supposedly unique winner must disagree with the independent solver.
        v=Reference().oracle(a.raw(key+'truth.bin'),[126],4)
        self.assertNotEqual(v,oracle)
        self.assertEqual(v['scores'].count(v['loss']),6)
        # Simulate an incorrect online oracle after receipt verification.
        get=a.get
        with patch.object(a,'get',side_effect=lambda k:oracle if k==key+'oracle.json' else get(k)):
            with self.assertRaisesRegex(ValueError,'full oracle'):audit(a)

    def test_reordered_decisions_and_time(self):
        a=self.a
        key='p10012/g1/search/'
        o=a.get(key+'oracle.json')
        log=a.raw(key+'fork/fixed_on.out').decode()
        check_log(log,o,[216],4,1,50000000)
        lines=log.splitlines()
        lines[1],lines[2]=lines[2],lines[1]
        with self.assertRaisesRegex(ValueError,'time order'):
            check_log('\n'.join(lines),o,[216],4,1,50000000)
        with self.assertRaises(ValueError):
            check_log(log,o,[216],4,0,50000000)
        with self.assertRaisesRegex(ValueError,'deadline'):
            check_log(log,o,[216],4,1,444301)
