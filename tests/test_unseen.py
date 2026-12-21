from unittest import TestCase
from struct import pack
from unseen.tasks import create,IDENTITY,reference,encode,candidate,roll
from unseen.twins import worlds
from unseen.inspect import transactions,check
from unseen.archive import Evidence
from unseen.study import ROOT,seed


class Unseen(TestCase):
    def test_new_family(self):
        for panel in ('dev','main'):
            task=create(seed(),panel,0,32)
            self.assertEqual([len(j['order']) for j in task['jobs']],[4,12,28,52])
            for j in task['jobs']:
                for t in j['prim']:
                    self.assertEqual(sorted(len(set(s)) for s in t),[8 if panel=='dev' else 7,8,8,8])
                self.assertEqual(all(len(set(s))==8 for s in j['reference']),panel=='dev')

    def test_equal_difficulties_different_need(self):
        a,b=[t for name,t in worlds(0)]
        self.assertEqual(a['jobs'][:3],b['jobs'][:3])
        x,y=a['jobs'][3],b['jobs'][3]
        self.assertEqual(x['examples'][:11],y['examples'][:11])
        self.assertNotEqual(x['examples'][-1],y['examples'][-1])
        self.assertEqual(x['order'][:2],list(reversed(y['order'][:2])))
        self.assertNotEqual(x['reference'],y['reference'])
        past=[IDENTITY]+[j['reference'] for j in a['jobs'][:3]]
        self.assertEqual(candidate(past[:3]+[past[2]],y['prim'],44),y['reference'])

    def test_forbidden_and_uninitialized_read(self):
        ins=2<<25|43
        raw=pack('<7I',3,4,0,ins,0,4,0)
        firmware=pack('<I',ins)
        for slots,mask,msg in [([None]*16,1,'uninitialized'),([0]*16,0,'disabled')]:
            with self.assertRaisesRegex(ValueError,msg):transactions(raw,firmware,slots,mask,0,0,1,1)
        with self.assertRaisesRegex(ValueError,'transaction result'):
            transactions(raw,firmware,[1]*16,1,0,0,1,1)
        with self.assertRaisesRegex(ValueError,'count'):
            transactions(raw[:-1],firmware,[0]*16,1,0,0,1,1)

    def test_archived_tampering(self):
        e=Evidence()
        p='eval/main-00/try0/'
        fw=e.read('home/binary/try0/guest.bin')
        task=create(seed(),'main',0,32)
        out=e.read(p+'run8.out').decode()
        def verify(t):
            return check(task,fw,8,t,lambda name:e.read(p+'8/'+name),400000,False)
        result=verify(out)
        with self.assertRaisesRegex(ValueError,'cost'):
            verify(out.replace('Z 0 '+str(result['actual']),'Z 0 1'))
        with self.assertRaisesRegex(ValueError,'boot clock'):
            verify(out.replace('B 8 73 73','B 8 73 72'))
        with self.assertRaisesRegex(ValueError,'proposal'):
            verify(out.replace('E 4 ','E 4 1',1))

    def test_delayed_failure(self):
        case=dict(worlds(29))['last']
        j=case['jobs'][3]
        history=[IDENTITY]+[x['reference'] for x in case['jobs'][:3]]
        history[3]=history[2]
        ref=reference(j,history)
        self.assertEqual((ref['correct'],ref['k']),(False,70))
        self.assertTrue(all(roll(ref['fn'],w,6)==w>>15 for w in j['examples']))
        self.assertEqual(sum(a!=b for x,y in zip(ref['fn'],j['reference']) for a,b in zip(x,y)),28)
