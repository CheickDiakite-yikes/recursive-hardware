"""Replay every guest trial, explanation and economics table from released primary data."""
import json,sys,random,collections
from pathlib import Path
from tools.record import require,sha
from .study import ROOT,lock,seed
from .tasks import create,ram
from .archive import Evidence
from .analyze import calculations
from .inspect import check,digest,parse


def validate_hardware(e,cfg):
    core=e.json('home/core/complete.json')
    prefix='home/core/try0/'
    limits=json.loads(Path('shared/config.json').read_text())
    for k in ['proof','fault']:
        text=e.read(prefix+k+'.out')
        require((b'no model found: SUCCESS!' if k=='proof' else b'model found: FAIL!') in text,'miter')
    require(e.json(prefix+'witness.json')['signal'],'fault is missing')
    require(e.read(prefix+'extension.v')==Path('unseen/extension.v').read_bytes(),'wrong RTL')
    require([r['seed'] for r in core['routes']]==limits['seeds'],'seeds')
    for r in core['routes']:
        rep=e.json(prefix+'route'+str(r['seed'])+'.json')
        clock,=rep['fmax'].values()
        require(clock['achieved']==r['mhz']>=limits['freq_mhz'],'frequency')
        for k,bound in limits['limits'].items():
            require(rep['utilization'][k]['used']==r[k]<=bound,'cap')
    fw=e.read('home/binary/try0/guest.bin')
    require(digest(fw)==cfg['firmware'],'firmware')
    return fw


def trials(log,g,m):
    start=[0,0,0]
    for event,val,*e in log[g,m]['events']:
        if event==3 and val>>28==11:break
        if event==4 and val<1<<31:
            yield val,tuple(a-b for a,b in zip(e,start))
            start=e


def interactions(log,g,v):
    # Difference of actual times between adjacent proposals. A post-draw
    # check of the instruction mechanism, independent of the fitted formula.
    for items in zip(*(trials(log,g,m) for m in range(1<<g)),strict=True):
        require(len(set(x[0] for x in items))==1,'trace mismatch')
        obs=items[0][0]
        p,q=obs>>21,obs>>18&7
        if not (p and q):continue
        a,b=1<<(p-1),1<<(q-1)
        delta=tuple(items[a][1][k]+items[b][1][k]-items[0][1][k]-items[a|b][1][k] for k in range(3))
        yield (v,min(12,1+(obs&255)),*delta)


def replay(e,cfg,fw,full=True,live=None):
    records={}
    counts=collections.Counter()
    known=set()
    pilot=[0]*12
    custom=0
    for panel,n in dict(dev=8,**cfg['panels']).items():
        for i in range(n):
            name=f'{panel}-{i:02d}'
            base=('dev3/' if panel=='dev' else 'eval/')+name+'/'
            row=e.json(base+'complete.json')
            root='development-v1' if panel=='dev' else seed()
            task=create(root,panel,i,cfg['tests'])
            require(row['sources']['master']==root and row['sources']['firmware']==digest(fw),'master or firmware')
            expected_order=list(range(12))
            random.Random(task['seed']+333).shuffle(expected_order)
            require(row['order']==expected_order,'assignment')
            for job in task['jobs']:
                for f in job['prim']+[job['reference']]:
                    require(f not in known and (min(map(lambda col:len(set(col)),f))==8)==(panel=='dev'),'duplicate or familiar')
                    known.add(f)
            path=base+row['attempt']+'/'
            require(e.json(path+'task.json')==json.loads(json.dumps(task)) and e.read(path+'image.bin')==ram(fw,task),'generator')
            if panel=='dev':
                for v in range(12):pilot[v]+=row['strategies'][str(v)]['charged']
            else:
                records[name]=row
                if live:
                    rerun=json.loads((live/name/'complete.json').read_text())
                    require(rerun['strategies']==row['strategies'] and rerun['order']==row['order'],'fresh trial '+name)
            if full:
                for f,d in row['files'].items():require(digest(e.read(base+f))==d,'modified raw file')
            for v in range(12):
                out=e.read(path+f'run{v}.out').decode()
                if full:
                    got=check(task,fw,v,out,lambda f:e.read(path+str(v)+'/'+f),cfg['cycles'],v in (0,6))
                    require(got==row['strategies'][str(v)],'derived result')
                if panel!='dev':
                    custom+=sum(m['ops'] for r in row['strategies'][str(v)]['rows'] for m in r['masks'].values())
                    if v in (0,6):
                        log=parse(out)[1]
                        for g in [2,3]:counts.update(interactions(log,g,v))
    require(pilot==cfg['pilot_cycles'],'development selection')
    for k,arms in cfg['sets'].items():require(min(arms,key=pilot.__getitem__)==cfg['winners'][k],'winner')
    for fname,content in calculations(records.__getitem__).items():require((ROOT/fname).read_text()==content,fname)
    print('Reproduced',len(records),'lineages,',len(known),'distinct primitive and target maps including development,',custom,'held-out PCPI retirements')
    return [list(k)+[n] for k,n in sorted(counts.items())]


def ledger(e):
    cost={}
    last=collections.defaultdict(float)
    for name in sorted(e.idx):
        if not name.endswith('/events.jsonl'):continue
        group=name.split('/')[0]
        if group=='home':group='final_'+name.split('/')[1]
        entry=cost.setdefault(group,dict(wall_s=0,calls=0,peak_bytes=0,failures=0))
        for record in map(json.loads,e.read(name).splitlines()):
            entry['wall_s']+=record['wall_s']
            entry['peak_bytes']=max(entry['peak_bytes'],record['peak_rss_bytes'])
            entry['calls']+=1
            entry['failures']+=int(record['exit']!=0)
            if group.startswith('final_'):last[record['stage']]+=record['wall_s']
    return dict(groups=cost,steps=dict(last),prior_to_eval_s=sum(v['wall_s'] for k,v in cost.items() if k!='eval'))


if __name__=='__main__':
    cfg=lock()
    e=Evidence()
    live=Path(sys.argv[2]) if sys.argv[1:2]==['--live'] else None
    counts=replay(e,cfg,validate_hardware(e,cfg),'--quick' not in sys.argv,live)
    packed=dict(host=ledger(e),columns=['program','examples','cycles','instructions','custom','two_parent_trials'],interactions=counts)
    path=ROOT/'audit.json'
    text=json.dumps(packed,sort_keys=True,indent=2)+'\n'
    if '--write' in sys.argv:path.write_text(text)
    else:require(path.read_text()==text,'audit ledger')
    print('Interactions',counts)
    print('All recorded times agree. Full operation audit', '--quick' not in sys.argv)
