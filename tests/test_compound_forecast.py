import unittest
from zipfile import ZipFile

from compound import check_forecast as check
from compound.forecast import fit, predict, random_table


class PredictionTests(unittest.TestCase):
    def test_disappear_at_depth_one(self):
        with ZipFile('compound/ordinary.zip') as z:
            for seed,model in [(10008,(24,-264)),(10050,(4,-44))]:
                self.assertEqual(fit(z,seed),model)
                gold={'bounds': [(i,0,1,0) for i in range(256)]}
                self.assertEqual(predict(gold,1,*model),[(11,0)]*257)
                self.assertGreater(predict(gold,7,*model)[0][1],0)

    def test_transient_miss_is_failure(self):
        expected=[(11,0)]*257
        observed=expected.copy()
        observed[36]=(11,-1)
        self.assertEqual(check.compare(expected,observed),[[37,0,-1]])
        observed[36]=(12,0)
        with self.assertRaisesRegex(ValueError,'count'):
            check.compare(expected,observed)
        with self.assertRaisesRegex(ValueError,'event'):
            check.compare(expected,expected[:-1])

    def test_targets_separate_and_equivariant(self):
        from ring.rules.oracle import validate
        tables={validate(random_table(s,d)) for s in range(10001,10097) for d in (1,7)}
        self.assertEqual(len(tables),192)
