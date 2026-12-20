import struct,unittest
from ring.results.archive import Reference,verify_ops
from ring.rules.oracle import teacher,target
from ring.packed.backend import score

class Portable(unittest.TestCase):
    def test_independent_scalar_reference(self):
        ref=Reference()
        seq=teacher(615)
        for n,d in enumerate([13,4,4,7]):
            prefix=seq[:n]
            t=target(prefix+[seq[n]],d,42)
            result=score(t,prefix,d,'swar-screen')
            result['bounds']=[list(row) for row in result['bounds']]
            self.assertEqual(ref.oracle(t,prefix,d),result)
    def test_faulty_transaction(self):
        # Yosys found this witness on a faulty wrap between cells 7 and 0.
        def record(z):return struct.pack('<7I',10,11,12,0x10ab,134217864,8,z)
        self.assertEqual(verify_ops(record(8),128),1)
        with self.assertRaises(ValueError):verify_ops(record(0),128)
        with self.assertRaises(ValueError):verify_ops(record(8)*2,128)
