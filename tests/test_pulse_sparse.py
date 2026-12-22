"""Regression and hostile controls for the sparse Pulse firmware."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
import unittest
from zipfile import ZipFile

from pulse import sparse


class TestSparse(unittest.TestCase):
    def test_allowed_search_masks(self):
        rows = [[(3,1)]]
        # Every byte subset, including holes in both words.
        for subset in range(256):
            mask = sum(255<<(8*i) for i in range(8) if subset>>i&1)
            for count in range(1,6):
                if subset.bit_count()-count>=4:
                    sparse.validate(mask,rows*count)
                else:
                    with self.assertRaises(ValueError):
                        sparse.validate(mask,rows*count)
        for i in range(64):
            partial = sparse.FULL^(1<<i)
            sparse.validate(partial,[[]])
            with self.assertRaisesRegex(ValueError,'partial'):
                sparse.validate(partial,rows)
        for bad in [-1,1<<64,False]:
            with self.assertRaises(ValueError):
                sparse.validate(bad,[[]])
        with self.assertRaises(ValueError):
            sparse.validate(sparse.FULL,[[],[(3,1)]])

    def test_scaled_score_identity(self):
        for total in range(65):
            for lane in range(min(total,8)+1):
                for digit in range(10):
                    self.assertEqual(16*total+digit-16*lane, ((total-lane)<<4)|digit)

    def test_rebuilt_executable_is_the_only_allowed_difference(self):
        ref = dict(attempt='try0',fit=True,sources={'mask':None,'vendor/picorv32.v':'a',
                   'pulse/bench.cpp':'b'},files={'try0/obj/Vsystem':'c','try0/debug.v':'d',
                   'try0/extension.v':'e'})
        local = deepcopy(ref)
        local['files']['try0/obj/Vsystem'] = 'f'
        with self.assertRaisesRegex(ValueError,'published simulator'):
            sparse.confirm(local,ref,False)
        sparse.confirm(local,ref,True)
        local['files']['try0/extension.v'] = 'g'
        with self.assertRaisesRegex(ValueError,'HDL'):
            sparse.confirm(local,ref,True)

    def test_bad_score_fails(self):
        with ZipFile(sparse.BASE) as base, ZipFile(sparse.BUNDLE) as z:
            key,old,physical,start,w,s,_ = next(sparse.cases(base))
            fw = z.read('small/fw/guest.bin')
            rows = z.read('small/'+key+'/sim.out').decode().splitlines()
            i = next(i for i,r in enumerate(rows) if i>rows.index('M 0') and r.startswith('E 4 '))
            fields = rows[i].split()
            fields[2] = str(int(fields[2])^1)
            rows[i] = ' '.join(fields)
            with self.assertRaisesRegex(ValueError,'score'):
                sparse.checked('\n'.join(rows),fw,physical,start,w,s,old)

    def test_offline_replay(self):
        with redirect_stdout(StringIO()):
            results = sparse.replay(sparse.BUNDLE)
        self.assertEqual(set(results),set(sparse.VARIANTS))
        for group in results.values():
            chain = group['chain']['arms']
            self.assertEqual(chain['1'],chain['4'])
            self.assertEqual(chain['1']['custom'],0)
            for arm in sparse.ARMS:
                for i,stage in enumerate(chain[arm]['stages']):
                    fixed = group['static'+str(i)]['arms'][arm]
                    self.assertEqual(fixed['stages'][0]['search'],stage['search'])


if __name__=='__main__':
    unittest.main()
