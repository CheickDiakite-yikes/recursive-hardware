"""Rebuild the parent in Verilator, restore a primary checkpoint and compare all events."""
import tempfile,sys,argparse
from pathlib import Path
from ring.demo.build import cases,select
from ring.results.audit import Archive,audit,require,sha
from ring.packed.backend import Run,hardware,generate_rtl,ALL
from ring.formal.check import mutant

def run():
    parser=argparse.ArgumentParser()
    parser.add_argument('--archive',default='ring/evidence/study.zip')
    parser.add_argument('--adverse',action='store_true')
    parser.add_argument('--seed',type=int)
    parser.add_argument('--live',action='store_true')
    p=parser.parse_args()
    a=Archive(p.archive)
    trials=cases(a)
    case=next(x for x in trials if x['seed']==p.seed) if p.seed else select(trials)[p.adverse]
    s=case['seed']
    key=f'p{s}/g1/search/fork/'
    print('Assigned stream',s,'first fitted rule',case['old'],'candidate',case['new'])
    print('Checkpoint',case['checkpoint'])
    print('256 decisions',case['semantic'])
    print('Candidate loss',case['loss'],'second',case['second'],'validation gain',case['gain'])
    print('Admitted' if case['eligible'] else 'Rejected: '+case['reason'])
    if case['core']:
        print('SAT passed, child cells',case['core']['cells'],'minimum MHz',case['core']['mhz'],'fits',case['core']['fits'])
    if p.live:
        with tempfile.TemporaryDirectory() as tmp:
            r=Run(Path(tmp)/'replay')
            core=hardware(Run(r.d/'new'),[case['old']],[])
            snap=r.d/'saved'
            snap.write_bytes(a.raw(key+'checkpoint'))
            require(sha(snap)==case['checkpoint'],'checkpoint')
            for side,mode in [('on',1),('off',0)]:
                for phase,B in [('fixed',50000000),('timed',case['B'])]:
                    label=phase+'_'+side
                    ops=r.d/(label+'.ops')
                    out=r.call(label,core['exe'],snap,mode,B,ops)
                    require(out.encode()==a.raw(key+label+'.out') and
                            sha(ops)==a.get(key+label+'.json')['ops_sha'],'live mismatch')
            print('Fresh parent proof and simulation passed. All four transcripts and transaction digests match.')
            x=mutant(Run(r.d/'fault'),generate_rtl(ALL))
            print('Deliberate bank wiring fault detected:',x)
    for i,k in enumerate(['on','off']):
        t=a.get(key+'timed_'+k+'.json')
        print(f"{k:>3}  {t['cycles']:>8,} cycles   {t['custom']:>5,} retirements   emission {t['winner']}   charged {case['C'][i]:,}")
    print('Fixed work',*(f'{ts[-1]:,}' for ts in case['times']),'cycles (enabled / software / bank)')
    print('Fraction of deadline saved: %.4f%%'%(case['effect']*100))
if __name__=='__main__':run()
