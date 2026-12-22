"""Build the standalone workbench and all primary tables from the archived transcripts."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from tools.record import require, sha
from .archive import Archive
from .build import LOCK
from .data_model import model, train, test
from .demo import render, kit
from .ledger import ledger, fixed_name
from .oracle import predictions
from .split import partition

BASE = Path('pulse')


def compare_workloads():
    # These are follow-up runs. Preserve their distinct programs and metric.
    from . import isolate, noise, transfer
    matched = isolate.replay()
    other = transfer.review(transfer.BASE)
    nulls = noise.check()
    for name, record in [('matched',matched),('transfer',other),('noise',nulls)]:
        expected = (json.dumps(record,sort_keys=True,indent=2)+'\n').encode()
        require((BASE/(name+'.json')).read_bytes()==expected,'follow-up table '+name)
    cal = [transfer.choose(matched,f)[0] for f in (False,True)]
    return [['Optical digits',*cal],['Semeion',other['chosen_cycles'],other['fixed_cycles']],
            *[[label,c['chosen'],c['fixed']] for label,c in zip(
             ('Random 1','Random 2','Random 3','All zero'),nulls.values(),strict=True)]]


def encode(x):
    return f'{x:016x}'


def rows_table(rows, preds, train_inputs):
    table = ['index,pixels,label,seen_binary_train,g0,g1,g2,g3,g4,exact,oneshot']
    for i,((x,y),gs) in enumerate(zip(rows,zip(*preds,strict=True),strict=True)):
        table.append(','.join(map(str,[i,encode(x),y,int(x in train_inputs),*gs])))
    return '\n'.join(table)+'\n'


def report(a):
    masks,exact = a.replay()
    timing = ledger(a,masks)
    meta = a.meta
    fixed = meta['controls']['opt']
    one = fixed['mask']
    centers = model()
    windows,_,valid = partition()
    rows = test()
    known = {x for x,_ in train()}
    unseen = [x not in known for x,_ in rows]
    trial_masks = masks+[exact,one]
    p = [predictions(rows,centers,x) for x in trial_masks]
    q = [predictions(valid,centers,x) for x in trial_masks]
    require(p[5]==p[0] and q[5]==q[0], 'lossy exact transform')
    for label,k in [('unpruned',0),('compiled',4),('deployed',4),('exact',5),('writeexact',5)]:
        actual = [v for i in range(4) for v in a.forks[label+str(i)]['stages'][0]['predictions']]
        require(p[k]==actual, 'test split order')
    def score(guesses,data):
        return sum(v==y for v,(_,y) in zip(guesses,data,strict=True))
    test_hits = [score(v,rows) for v in p]
    valid_hits = [score(v,valid) for v in q]
    def within(hits,n):
        return (max(hits[0],hits[-1])-hits[4])*100<=n*LOCK['max_loss_pp']
    gates = dict(validation=within(valid_hits,len(valid)),test=within(test_hits,len(rows)))
    gates['rebuild_over_live'] = timing['static_s']<=(1-LOCK['minimum_effect_percent']/100)*timing['live_s']
    gates['rebuild_over_retained'] = timing['static_s']<=(1-LOCK['minimum_effect_percent']/100)*timing['retained_s']
    gates['rebuild_pass'] = all(gates.values())
    first = next(i for i,(_,y) in enumerate(rows) if p[0][i]==y!=p[4][i])
    mistake = next(i for i,(_,y) in enumerate(rows) if all(v[i]==p[0][i]!=y for v in p))
    gallery = [first,mistake]
    for label in range(10):
        gallery.append(next(i for i,(_,y) in enumerate(rows) if y==label and i not in gallery and p[0][i]==y))
    routes = {k:[{field:r[field] for field in
              ('seed','TRELLIS_COMB','TRELLIS_FF','DP16KD','MULT18X18D','ALU54B','mhz','bytes','bit')
              if field in r} for r in v['routes']] for k,v in meta.items() if 'routes' in v}
    entries = []
    for i,mask in enumerate(masks+[exact]):
        chip = routes[fixed_name(mask)]
        cycles, scores = None, []
        if i<4:
            scores = a.forks['chain']['stages'][i]['scores']
            cycles = {name:a.forks[which+str(i)]['arms'][mode]['stages'][0]['search']
                      for name,which,mode in [('static','static','0'),('live','live','0'),
                                              ('software','live','1'),('generic','live','2')]}
        entries.append(dict(mask=encode(mask),test=test_hits[i],valid=valid_hits[i],
                            comb=chip[0]['TRELLIS_COMB'],mhz=min(r['mhz'] for r in chip),
                            scores=scores,cycles=cycles))
    mutation = a.data['live']['traffic.out'].splitlines()[0].decode().split()
    good,bad = [int(t.split('=')[1]) for t in mutation[2:]]
    fault = (f'We broke the write so the upper half kept its old value. '
             f'The simulator reproduced the proof tool’s counterexample. '
             f'The damaged unit counted {bad} bits where the correct unit counted {good}.')
    demo = dict(centers=list(map(encode,centers)),stages=entries[:5],exact=entries[5],
                comparisons=compare_workloads(),
                windows=[[[encode(x),y] for x,y in window] for window in windows],
                dedicated=[routes[label][0]['TRELLIS_COMB'] for label in ('direct','reduced')],
                fork=meta['chain']['state'],fault=fault,
                samples=[[encode(rows[i][0]),rows[i][1]] for i in gallery],
                costs=dict(live=timing['live_s']*1000,static=timing['static_s']*1000,
                           native=meta['native']['median_s']*1000,full_test=test_hits[0],
                           oneshot_test=test_hits[-1],oneshot=encode(one)))
    hit_by_digit = [[sum(y==c==v for (_,y),v in zip(rows,pr)) for pr in p] for c in range(10)]
    outcomes = Counter(f'{int(v==y)}{int(u==y)}' for (_,y),v,u in zip(rows,p[0],p[4]))
    diag = dict(test_counts=[sum(y==c for x,y in rows) for c in range(10)],
                order=['G0','G1','G2','G3','G4','exact','one_shot'],
                valid_hits=valid_hits,test_hits=test_hits,by_digit=hit_by_digit,
                binary_seen_in_train=len(rows)-sum(unseen),distinct_binary_test=len({x for x,y in rows}),
                unseen_hits=[sum(ok and v==y for ok,v,(_,y) in zip(unseen,pr,rows)) for pr in p],
                correct_full_then_final=dict(outcomes),
                predictions_changed=sum(i!=j for i,j in zip(p[0],p[4])),
                gallery_indices=gallery,one_shot=dict(mask=encode(one),correct=fixed['correct'],
                    greedy=list(map(encode,meta['controls']['greedy'])),
                    distribution=dict(sorted(Counter(v for x,v in fixed['scores']).items()))))
    forks = {k:dict(work=v['work'],order=v['order'],prefix=v['prefix'],arms=v['arms'],
                    checkpoint=sha256(a.data[k]['state']).hexdigest(),
                    trace=sha256(a.data[k]['sim.out']).hexdigest()) for k,v in a.forks.items()}
    return dict(demo=demo,accuracy=diag,gates=gates,ledger=timing,hardware=routes,forks=forks),rows_table(rows,p,known)


def repeat(a,b):
    for name in a.forks:
        for key in ['state','image.bin','sim.out']:
            require(a.data[name][key]==b.data[name][key],'repeat mismatch '+name+'/'+key)
    require(a.data['fw']['guest.bin']==b.data['fw']['guest.bin'],'firmware drift')
    counted = 0
    for name,m in a.meta.items():
        if 'routes' in m:
            require(m['routes']==b.meta[name]['routes'],'route metrics drift '+name)
            for key in a.data[name]:
                if key.endswith('.bit'):
                    require(a.data[name][key]==b.data[name][key],'bitstream drift')
                    counted+=1
    print('Matched firmware,',len(a.forks),'states, images and traces,',counted,'bitstreams and all route metrics.')


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--archive',type=Path,default=BASE/'receipts.zip')
    parser.add_argument('--output',type=Path,help='emit a derived report here instead of checking the published copy')
    parser.add_argument('--compare',type=Path,help='audit an independent second archive and require equal traces and routes')
    args=parser.parse_args()
    a=Archive(args.archive)
    summary,csv=report(a)
    summary['archive_sha256']=sha(args.archive)
    bundle=kit(a)
    outputs={'results.json':(json.dumps(summary,sort_keys=True,indent=2)+'\n').encode(),
             'predictions.csv':csv.encode(),'studio.html':render(summary['demo'],bundle).encode(),
             'pulse-kit.zip':bundle}
    if args.compare:
        b=Archive(args.compare)
        b.replay()
        repeat(a,b)
    if args.output:
        args.output.mkdir(exist_ok=True,parents=True)
    for file,raw in outputs.items():
        if args.output:
            (args.output/file).write_bytes(raw)
        else:
            require(raw==(BASE/file).read_bytes(), 'published report mismatch '+file)
    print(len(a.forks),'checkpoints,',sum(len(t['arms']) for t in a.forks.values()),'arms,',
          sum(len(t) for t in summary['hardware'].values()),'routes')
    print('G0..G4 / exact / exhaustive one-shot',summary['accuracy']['test_hits'],'of 1797')
    for label in ['live','static','retained']:
        print(label,round(summary['ledger'][label+'_s']*1000,5),'ms')
    print('Rebuild passed:',summary['gates']['rebuild_pass'])


if __name__=='__main__':
    main()
