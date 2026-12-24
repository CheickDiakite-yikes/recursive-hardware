"""Pack and replay the third-search factorial. Compact archive needs no HDL tools."""
from collections import Counter
import csv
from io import StringIO
import json
from pathlib import Path
import sys
from zipfile import ZipFile,ZIP_DEFLATED,ZipInfo

from . import study as s
from .barrier import isolated
from .tasks import PANELS
from tools.record import require,sha,save

HERE=Path('compound')
PINS={'ordinary':'dd991b986cba5344037f965a93edc72e790290ca4cbde509a938ea812d6e2fe5',
      'isolated':'ebe96a38759715d520a7bbe6793de3fb49758f3d276789142c5fc8c83e6527f9'}
VARIANTS=tuple(PINS)
OLD_LOGS={'both':'fork/fixed_on','first':'fork/fixed_off','neither':'fork/sw','bank':'bank/full'}
RETAIN=['result.json','truth.bin','guest.bin','events.jsonl','firmware.json','boot.out','initial.json']
LOGS=[mode+'.out' for mode in s.MODES]


def pack(base,variant,dest):
    old=s.archive()
    ref=s.Reference()
    with ZipFile(dest,'x') as out:
        def add(k,payload):
            out.writestr(ZipInfo(k),payload,compress_type=ZIP_DEFLATED,compresslevel=8)
        for key in ['identity.json','core/core.json','core/events.jsonl','core/extension.v','core/sim.cpp']:
            add(key,(base/key).read_bytes())
        if variant=='isolated':
            add('barrier.json',(base/'barrier.json').read_bytes())
        for task in s.tasks(old):
            name=s.job_name(task)
            path=base/(name+'.zip')
            meta=(base/(name+'.json')).read_bytes()
            require(json.loads(meta)['sha']==sha(path),'job hash')
            row,panel,depth,target,_=task
            gold=ref.oracle(target,row['prefix'],depth)
            with ZipFile(path) as z:
                code,head=(isolated if variant=='isolated' else s.sources)(row['prefix'])
                require(z.read('bank.h')==head.encode() and z.read('joint.c')==code.encode(),'wrong source')
                result=json.loads(z.read('result.json'))
                require(s.digest(z.read('checkpoint'))==result['state']['checkpoint'] and
                        s.digest(z.read('image.bin'))==result['state']['image'],'wrong checkpoint')
                for key in s.MODES:
                    ops=z.read(key+'.ops')
                    require(s.digest(ops)==result['arms'][key]['ops'],'instruction checksum')
                    s.verify_ops(ops,s.opcodes(row['prefix'],key,gold,depth),result['arms'][key]['cycles'])
                add(name+'/receipt.json',meta)
                for k in RETAIN+LOGS:
                    add(name+'/'+k,z.read(k))


def signs(items):
    seq=list(items)
    return dict(positive=sum(v>0 for v in seq),zero=seq.count(0),negative=sum(v<0 for v in seq),
                total=sum(seq),min=min(seq),max=max(seq))


def contrast(m):
    n,a,b,d=[m[k] for k in ('neither','first','second','both')]
    i=a+b-n-d
    product=a*b-n*d
    require(product==(n-a)*(n-b)+n*i,'ratio identity')
    return dict(interaction=i,product=product,first_gain=n-a,second_gain=n-b,
                extra_from_second=a-d,extra_from_first=b-d,bank_lead=d-m['bank'])


def check_events(events,read,seed,panel):
    require([v['stage'] for v in events]==['compile','extract','boot']+s.order(seed,panel),'wrong order')
    boot=events[2]['command']
    require(boot[2:4]==['-1','0'] and boot[1].endswith('/state.tmp') and
            boot[4]==str(Path(boot[1]).with_name('image.bin')),'boot image')
    for event in events:
        name=event['stage']
        require(event['exit']==0 and 'timeout' not in event and event['wall_s']>0,'failed child')
        if name in s.MODES:
            exe,snap,mode,budget,ops=event['command']
            require(int(mode)==s.MODES.index(name) and int(budget)==s.BUDGET and
                    ops.endswith('/'+name+'.ops') and snap==str(Path(boot[1]).with_name('checkpoint'))
                    and exe==events[2]['command'][0],'wrong mode, checkpoint or budget')
        output=read(name+'.out') if name in s.MODES or name=='boot' else None
        if output is not None:
            require(event['stdout_sha']==s.digest(output),'child output')


def record(read,task,gold,core,old,variant):
    row,panel,depth,t,teacher=task
    seed,prefix=row['seed'],row['prefix']
    events=[json.loads(line) for line in read('events.jsonl').splitlines()]
    check_events(events,read,seed,panel)
    fw=read('guest.bin')
    image=(fw.ljust(0x6800,b'\0')+s.b.payload(t,depth)).ljust(32768,b'\0')
    state=json.loads(read('initial.json'))
    require(json.loads(read('firmware.json'))==dict(prefix=prefix,mode='swar-screen',size=len(fw),sha=s.digest(fw)),'firmware')
    require(read('truth.bin')==t and state['truth']==s.digest(t) and state['depth']==depth
            and state['prefix']==prefix and state['hw']==list(s.b.ALL)
            and state['exe']==core['exe_sha'] and state['firmware']==s.digest(fw)
            and state['image']==s.digest(image) and 0<len(fw)<0x6800,'task identity')
    result=json.loads(read('result.json'))
    fields=dict(seed=seed,panel=panel,depth=depth,prefix=prefix,winner=gold['id'],
                loss=gold['loss'],runner_up=gold['runner_up'],teacher=teacher,held=panel=='fresh',
                prior_ok=row['prior_ok'],original_chain=row['eligible'],state=state)
    require(result==dict(**fields,arms=result['arms']) and set(result['arms'])==set(s.MODES),'outcome')
    v=result['arms']
    require(v['both']==v['sham'],'sham drift')
    for mode in s.MODES:
        log=read(mode+'.out')
        checked=s.trace(log.decode(),prefix,mode,gold,depth)
        require(dict(**checked,ops=v[mode]['ops'])==v[mode],'timing or candidate trace')
        if variant=='ordinary' and panel=='original' and mode in OLD_LOGS:
            earlier=old.raw(f'p{seed}/g2/search/{OLD_LOGS[mode]}.out')
            require(earlier==log,'archived trace changed')
    times={k:v[k]['cycles'] for k in s.MODES}
    metrics=contrast(times)
    inst={k:v[k]['retired'] for k in s.MODES}
    require(len({v[k]['semantic'] for k in v})==1,'semantic mismatch')
    result=dict(variant=variant,seed=seed,panel=panel,prior_ok=row['prior_ok'],original_chain=row['eligible'],
                r1=prefix[0],r2=prefix[1],winner=gold['id'],teacher=teacher,loss=gold['loss'],
                second_score=gold['runner_up'],calls_per_rule=v['first']['count'],**times,**metrics,
                retired_interaction=contrast(inst)['interaction'],semantic=v['both']['semantic'])
    return result,events


def rows(variant,old,ref,replay=None,jobs=192):
    events=[]
    rows=[]
    path=Path(replay) if replay else HERE/(variant+'.zip')
    if not replay:
        require(sha(path)==PINS[variant],'compact archive changed')
    with ZipFile(path) as z:
        hashes=json.loads(z.read('identity.json'))
        if variant=='isolated':
            doc=json.loads(z.read('barrier.json'))
            hashes.update({'compound/barrier.py':doc['barrier'],'compound/BARRIER.md':doc['plan']})
        require(all(h==sha(f) for f,h in hashes.items()),'sources changed')
        core=json.loads(z.read('core/core.json'))
        require(s.digest(z.read('core/extension.v'))==core['rtl']==old.cores['all']['rtl_sha']
                and s.digest(z.read('core/sim.cpp'))==core['monitor'],'simulator')
        events.extend(json.loads(l) for l in z.read('core/events.jsonl').splitlines())
        for task in s.tasks(old):
            row,panel,depth,t,_=task
            gold=ref.oracle(t,row['prefix'],depth)
            def read(k):
                return z.read(s.job_name(task)+'/'+k)
            rec,launch=record(read,task,gold,core,old,variant)
            rows.append(rec)
            events.extend(launch)
    require(len(rows)==jobs and len(events)==jobs*9+1,'coverage')
    return rows,dict(processes=len(events),peak_child_bytes=max(e['peak_rss_bytes'] for e in events),
                     host_s_by_stage={k:round(sum(e['wall_s'] for e in events if e['stage']==k),6)
                                      for k in sorted({e['stage'] for e in events})})


def describe(rows):
    metrics={key:signs(r[key] for r in rows) for key in (
        'interaction','product','extra_from_first','extra_from_second','bank_lead','retired_interaction')}
    return dict(n=len(rows),**metrics,cycles={m:sum(r[m] for r in rows) for m in s.MODES},
                arithmetic_only=sum(r['product']>0 and r['interaction']==0 for r in rows),
                explained_at_four=sum(4*r['retired_interaction']==r['interaction'] for r in rows),
                nearest_bank=min(rows,key=lambda r:r['bank_lead'])['seed'],
                unique_true=sum(r['teacher']==r['winner'] and r['loss']<r['second_score'] for r in rows))


def collect():
    old,ref=s.archive(),s.Reference()
    all_rows=[]
    data={}
    for v in VARIANTS:
        values,resource=rows(v,old,ref)
        all_rows+=values
        data[v]=dict(resources=resource)
        for panel in PANELS:
            cases=[r for r in values if r['panel']==panel]
            data[v][panel]=dict(all=describe(cases),prior_admitted=describe([r for r in cases if r['prior_ok']]))
            if panel=='original':
                data[v][panel]['admitted']=describe([r for r in cases if r['original_chain']])
    pairs=list(zip(all_rows[:192],all_rows[192:],strict=True))
    require(all((a['seed'],a['panel'],a['semantic'])==(b['seed'],b['panel'],b['semantic'])
                for a,b in pairs),'control changed work')
    data['changes']={m:signs(b[m]-a[m] for a,b in pairs) for m in (*s.MODES,'interaction')}
    data['changes']['absolute']=[sum(abs(x['interaction']) for x in part) for part in zip(*pairs)]
    data['changes']['signs']=dict(Counter(str((a['interaction']>0)-(a['interaction']<0))+' to '+
                        str((b['interaction']>0)-(b['interaction']<0)) for a,b in pairs))
    text=StringIO()
    w=csv.DictWriter(text,fieldnames=list(all_rows[0]),lineterminator='\n')
    w.writeheader()
    w.writerows(all_rows)
    return data,text.getvalue()


if __name__=='__main__':
    args=sys.argv[1:]
    if len(args)==3 and args[0]=='compare':
        variant=args[1]
        require(variant in VARIANTS,'variant')
        records,_=rows(variant,s.archive(),s.Reference(),args[2])
        table=StringIO()
        writer=csv.DictWriter(table,fieldnames=list(records[0]),lineterminator='\n')
        writer.writerows(records)
        with (HERE/'factorial.csv').open() as expected:
            require(''.join(x for x in expected if x.startswith(variant+','))==table.getvalue(),
                    'replication differs')
        print(variant,len(records),'identical outcome rows')
    elif len(args)==3 and args[0]=='pack':
        variant=args[1]
        require(variant in VARIANTS,'variant')
        # Keep the published traces immutable. New wall times will differ.
        pack(Path(args[2]),variant,Path(args[2]).with_suffix('.compact.zip'))
    else:
        data,csv_text=collect()
        summary=HERE/'factorial.json'
        table=HERE/'factorial.csv'
        if args==['--write']:
            save(summary,data)
            table.write_text(csv_text)
        else:
            require(not args and json.loads(summary.read_bytes())==data and
                    table.read_text()==csv_text,'derived files changed')
        print(data['changes'])
        for v in VARIANTS:
            for p in PANELS:
                r=data[v][p]['all']
                print(v,p,r['interaction'],r['bank_lead'],r['product']['positive'])
