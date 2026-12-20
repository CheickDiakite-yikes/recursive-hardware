"""Compile a self-contained trace explorer. No network dependencies."""
import csv,json,sys,zipfile
from pathlib import Path
from ring.results.audit import Archive,name,audit,require,load
from ring.packed.backend import sha_bytes
from ring.rules.logic import formula

def cases(a):
    result=[]
    for r in a.rows:
        if r['stage']!=1:continue
        seed=r['seed']
        d=f'p{seed}/g1/search/'
        ts=[]
        for k in ['fork/fixed_on','fork/fixed_off','bank/full']:
            v,m=a.trace(d+k)
            ts.append([x[2] for x in v])
        u,_=a.trace(d+'fork/fixed_on')
        state=a.get(d+'fork/initial.json')
        meta=a.get(d+'fork/fixed_on.json')
        parent=r['prefix'][0]
        c=a.cores.get(name([parent,r['proposal']]))
        report=None
        if c:
            core='cores/'+name(c['ids'])+'/'
            require(b'SAT proof finished - no model found: SUCCESS!' in a.raw(core+'proof.out'),'proof')
            report=dict(cells=c['routes'][0]['TRELLIS_COMB'],mhz=round(min(x['mhz'] for x in c['routes']),2),
                fits=c['fits'],rtl=c['rtl_sha'],proof=sha_bytes(a.raw(core+'proof.out')))
        reasons=r['reasons']+([] if r['prior_ok'] else ['parent rejected'])
        result.append(dict(seed=seed,old=parent,new=r['proposal'],oldExpr=formula(parent),newExpr=formula(r['proposal']),
           loss=r['loss'],second=r['second'],eligible=r['eligible'],reason=', '.join(reasons),gain=r.get('gain'),
           on=r['success_on'],off=r['success_off'],effect=r['effect'],C=[r['C_on'],r['C_off']],B=r['budget'],
           checkpoint=state['checkpoint'],semantic=meta['semantic'],times=ts,ops=[v[4] for v in u],
           payloads=[v[1] for v in u],core=report))
    return result

def select(allcases):
    demo=next((r for r in allcases if r['on'] and not r['off']),allcases[0])
    adverse=next((r for r in allcases if not r['eligible']),min(allcases,key=lambda v:v['effect']))
    return demo,adverse

def build(bundle,endpoint,mutation):
    a=Archive(bundle)
    stats=audit(a)
    trials=cases(a)
    extras=[]
    if a.cfg['phase']=='confirmatory':
        with zipfile.ZipFile('ring/evidence/latency.zip') as delay,zipfile.ZipFile('ring/evidence/folded.zip') as hardware:
            extras=list(csv.DictReader(Path('ring/tables/folded.csv').open()))
            def times(z,path):
                ev=[list(map(int,x.split()[1:])) for x in z.read(path).splitlines() if x.startswith(b'E ')]
                require(len(ev)==258 and [v[1] for v in ev]==trial['payloads'],'supplement mismatch')
                return [v[2] for v in ev]
            for trial in trials:
                s=trial['seed']
                trial['delayed']={k:times(delay,f'p{s}/on{k}.out') for k in [1,4,8,16,32,64]}
                trial['folded']={w:times(hardware,f'w{w}/p{s}-g1/full.out') for w in [1,2,4,8,16]}
    pro,con=select(trials)
    data=dict(trials=trials,extras=extras,first=pro['seed'],adverse=con['seed'],phase=a.cfg['phase'],
              primary=stats['primary'],fault=load(mutation))
    path=Path('ring/demo/app.html')
    page=path.read_text().replace('/*RECORDS*/null',json.dumps(data,separators=(',',':')))
    require('/*RECORDS*/' not in page and 'const dataset={' in page,'data insertion')
    Path(endpoint).write_text(page)
    print('Replay cases',len(trials),'first deadline crossing',pro['seed'],'adverse',con['seed'])
if __name__=='__main__':build(*sys.argv[1:])
