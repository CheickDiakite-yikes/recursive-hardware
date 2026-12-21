"""Reconstruct tables from event edges. --full replays each archived transaction."""
from pathlib import Path
from struct import unpack_from
from math import ceil
from itertools import groupby
import json,sys
from tools.record import save,sha,require
from .archive import Evidence,digest
from .replay import expected,verify
from .dispatch import equal_ops
from .model import TEST,series,train,simulate,delay,interval,COST

OUT=Path('crossing/cycles.json')
ARMS=['private','shared','learned','follow']


def events(blob):
    lines=blob.decode().splitlines()
    e=[list(map(int,x.split()[1:])) for x in lines if x.startswith('E ')]
    c,start,end,retired,accepted,custom,reads,stores,fetch,waits=map(int,lines[-1].split()[1:])
    require(start+c==end and accepted==custom and not waits and e[0][2]==0 and e[-1][2]==c and
            sum(int(x.split()[2]) for x in lines if x.startswith('P '))==retired,'counter')
    return e,c,custom


def collect(ev,seed,policy,full):
    trace=series(seed)
    result=dict(seed=seed)
    for kind in ('bank','rom'):
        controls={}
        for key in ('live','fast'):
            folder=f'{key}/{seed}-{kind}'
            record=ev.json(folder+'/complete.json')
            base=folder+'/'+record['attempt']+'/'
            binary=ev.read(base+'image.bin')
            require(digest(binary)==record['files'][record['attempt']+'/image.bin'],'image changed')
            require(list(unpack_from('<384I',binary,0x6800))==trace,'stream')
            require(len(ev.read(base+'state'))>32768,'checkpoint')
            if key=='live':require(list(unpack_from('<272I',binary,0x7000))==sum(policy,[]),'policy')
            target=result.setdefault(key,{})
            for m,name in enumerate(['rom'] if kind=='rom' else ARMS[:3+(key=='fast')]):
                meta=record[name]
                blob=ev.read(base+f'arm{m}.out')
                e,cycles,count=events(blob)
                require(count==meta['ops'] and cycles==meta['cycles'] and digest(blob)==meta['events'],'record')
                states=simulate(policy if m==2 else delay(0),trace)['state'] if m>=2 else [m*16]*384
                require([v[0] for v in e]==[2]+[3]*384+[4]*24+[7] and
                        [v[1] for v in e[1:385]]==states and e[-1][1]==states[-1],'choices')
                opcount=0 if kind=='rom' else 16
                last=16 if m==1 else 0
                for a,pos,row in zip(trace,states,e[1:385],strict=True):
                    opcount+=4*(136 if kind=='rom' else COST[a][pos])+(pos!=last)
                    require(opcount==row[4],'retired operations differ')
                    last=pos
                require(count==opcount,'total ops')
                final=[r[1] for r in e[385:-1]]
                require(final==meta['final']==result.setdefault('final',final),'state mismatch')
                path=base+f'ops{m}.bin'
                require(ev.idx[path]==meta['raw'],'raw hash')
                if full:
                    raw=ev.read(path)
                    require(len(raw)==28*count and verify(raw,binary,expected(trace,4,states,kind=='rom'))==final,'replay')
                    if key=='live':controls[name]=raw
                    elif m<3:require(equal_ops(controls[name],raw),'work changed')
                target[name]=cycles
    return result


def summary(rows,key,training):
    data=[r[key] for r in rows]
    controls=['endpoints','rom','private']+(['follow'] if key=='fast' else [])
    d={}
    for k in controls:
        value=[min(r['private'],r['shared']) if k=='endpoints' else r[k] for r in data]
        dif=[a-r['learned'] for a,r in zip(value,data,strict=True)]
        d[k]=dict(interval([v/u for v,u in zip(dif,value,strict=True)]),aggregate=sum(dif),
                  after_training=sum(dif)-training,
                  break_even_streams=ceil(training*len(rows)/sum(dif)) if sum(dif)>0 else None,
                  losses=[r['seed'] for r,v in zip(rows,dif,strict=True) if v<0])
    return dict(totals={k:sum(row[k] for row in data) for k in data[0]},comparisons=d)


def inspect(full):
    ev=Evidence()
    tr=train()['learned']
    meta=ev.json('live/train/complete.json')
    e,training,count=events(ev.read('live/train/try0/arm0.out'))
    require(training==meta['stats']['cycles'] and count==0 and
            tr['prob']==meta['prob']==[v for i,v,*_ in e if i==3] and
            sum(tr['policy'],[])==meta['table']==[v for i,v,*_ in e if i==4],'guest learning')
    cores={}
    for key in ('core','hw','fit'):
        for kind in ('bank','rom'):
            prefix=f'{key}/{kind}/'
            info=ev.json(prefix+'complete.json')
            cores[key+'-'+kind]=[info['eligible'],[{k:r[k] for k in ['seed','TRELLIS_COMB','TRELLIS_FF','DP16KD',
                      'MULT18X18D','ALU54B','mhz']} for r in info['routes']]]
            require(info['eligible']==(key=='fit' or kind=='rom'),'hardware')
            for r in info['routes']:
                routed=ev.json(prefix+'try0/route'+str(r['seed'])+'.json')
                require(next(iter(routed['fmax'].values()))['achieved']==r['mhz'] and
                        all(r[k]==v['used'] for k,v in routed['utilization'].items()),'route')
            require(b'SUCCESS!' in ev.read(prefix+'try0/proof.out') and
                    b'FAIL!' in ev.read(prefix+'try0/fault.out') and ev.read(prefix+'try0/witness.json'),'proof')
    rows=[collect(ev,s,tr['policy'],full) for s in TEST]
    ledger={}
    for name in ev.idx:
        if not name.endswith('events.jsonl'):continue
        label=name.split('/')[0]
        for item in map(json.loads,ev.read(name).splitlines()):
            require(item['exit']==0 and not item.get('timeout'),'run failure')
            bucket=ledger.setdefault(label,dict(wall_s=0,peak_bytes=0,commands=0))
            bucket['wall_s']+=item['wall_s']
            bucket['commands']+=1
            bucket['peak_bytes']=max(bucket['peak_bytes'],item['peak_rss_bytes'])
    result=dict(training=training,rows=rows,cores=cores,ledger=ledger)
    for key in ['live','fast']:result[key]=summary(rows,key,training)
    return result


if __name__=='__main__':
    obj=inspect('--full' in sys.argv)
    if '--write' in sys.argv:
        require(not OUT.exists(),'exists')
        save(OUT,obj)
    else:require(obj==json.loads(OUT.read_text()),'cycle table')
    for k in ('live','fast'):
        print(k,obj[k]['totals'])
        for name,r in obj[k]['comparisons'].items():print(name,r['wins'],round(r['mean'],6),r['aggregate'],r['break_even_streams'])
