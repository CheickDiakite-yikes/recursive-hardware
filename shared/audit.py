"""Read only the public archive. Reconcile scores, paired logs, costs and raw grids."""
from collections import Counter
from pathlib import Path
import hashlib,json,statistics,struct,sys,zipfile
from tools.record import require,save,sha
from bootstrap.experiment import fit
from bootstrap.isa import BASES,read_guest
from bootstrap.units import evaluate
from .export import ARCHIVE,FOLDERS
from .loop import verify_choice
from .solver import coverage,greedy,value,strict
from .prune import check,fresh
from .engine import streams
from .scaling import summary
from .weighted import analyze,extrema


def digest(b):return hashlib.sha256(b).hexdigest()


def read_arm(raw,ops):
    rows={'E':[],'M':[],'P':[]}
    for line in raw.decode().splitlines():
        tag,*numbers=line.split()
        rows[tag].append(list(map(int,numbers)))
    e=rows['E']
    m,=rows['M']
    require(e[0][:3]==[2,0,0] and e[-1][0]==7 and
            all(x[2]<y[2] for x,y in zip(e,e[1:])),'event timing')
    require(e[-1][2:]==[m[0],m[3],m[5]] and m[2]-m[1]==m[0] and not m[-1],'edge count')
    require(len(ops)==28*m[4]==28*m[5] and sum(n for _,n in rows['P'])==m[3],'transactions')
    return dict(cycles=m[0],events=[x[:2] for x in e],retired=m[3],custom=m[5],
                first=next((x[2] for x in e if x[0]==3),None),stamps=e)


def difference(rows,i,j):
    vals={name:r[i]/r[j] for name,r in rows.items()}
    worst=min(vals,key=vals.get)
    return dict(n=len(rows),wins=sum(v>1 for v in vals.values()),ties=sum(v==1 for v in vals.values()),
                median=statistics.median(vals.values()),min=vals[worst],worst=worst,max=max(vals.values()),
                total=[sum(r[t] for r in rows.values()) for t in (i,j)])


def scan(z):
    index=json.loads(z.read('index.json'))
    require(len(index)+1==len(z.namelist()) and set(index)==set(z.namelist())-{'index.json'},'archive inventory')
    J=lambda path:json.loads(z.read(path))
    D=lambda path:J(path+'/complete.json')
    events=[]
    for name,h in index.items():
        data=z.read(name)
        require(digest(data)==h,'bad entry '+name)
        if name.endswith('events.jsonl') and name.split('/')[0] in FOLDERS:
            for line in data.splitlines():
                item=json.loads(line)
                require(not item['exit'] and not item.get('timeout'),'run did not finish')
                stdout=name[:-12]+item['stage']+'.out'
                if stdout in index and item['stdout_sha']!=index[stdout]:
                    require(item['stage']=='synth' and b'<project>' in z.read(stdout),'stdout hash '+stdout)
                events.append(item)
    costs={}
    for e in events:
        label=e['stage']
        c=costs.setdefault(label,dict(count=0,seconds=0,peak_bytes=0))
        c['count']+=1
        c['seconds']+=e['wall_s']
        c['peak_bytes']=max(c['peak_bytes'],e['peak_rss_bytes'])
    out=dict(entries=len(index),commands=len(events),costs=costs)
    def arms(folder):
        return [read_arm(z.read(folder+f'/arm{i}.out'),z.read(folder+f'/ops{i}.bin')) for i in (0,1)]
    cores={}
    for label in ['h1/base','h1/greedy','h1/exact','closed/base','closed/parent','closed/child']:
        t=label+'/try0/'
        d=D(label)
        require(d['eligible'] and fit(d['routes']) and [r['seed'] for r in d['routes']]==[7,19,41],'routes')
        for r in d['routes']:
            raw=J(t+'route'+str(r['seed'])+'.json')
            require(next(iter(raw['fmax'].values()))['achieved']==r['mhz'] and
                    all(r[k]==v['used'] for k,v in raw['utilization'].items()),'route mismatch')
        require(b'SUCCESS!' in z.read(t+'proof.out'),'miter')
        if d['units']:
            require(b'FAIL!' in z.read(t+'fault.out') and J(t+'witness.json')['signal'],'fault')
        cores[label]=d['routes']
    out['cores']=cores
    words=strict(json.load(open('shared/config.json')))
    small=J('s1/short/compute.out')
    require(json.loads(json.dumps(coverage(words,3)))==small['strict']['opt'] and
            greedy(words,3)[0]==small['strict']['default'],'short')
    out['theory']=dict(ratios=[small[k]['ratio'] for k in ('1','2','3','4','strict')],
        dictionaries=[small[k]['opt']['examined'] for k in ('1','2','3','4','strict')],
        census=J('s1/census/compute.out')['counts'],large=[J('s1/'+k+'/compute.out')['ratio']
        for k in ('large','strict_large')],uniform=J('s1/curves/compute.out')['uniform'],
        unit=J('xc/enumerate.out')['stats'],weighted=J('wstudy/census/try0/small.out')['stats'])
    out['strict']={}
    for label in ['greedy','exact']:
        d=D('h1/'+label)
        sel=D('h1/base')['selection'][label]
        require(d['plan']==sel['plan'] and value(words,set(map(tuple,d['plan'])))==sel['events'][-1][1],'plan')
        rows=[]
        for j,p in enumerate(d['pairs']):
            t=f'h1/{label}/try0/p{j}'
            a,b=arms(t)
            require(digest(z.read(t+'/state'))==p['checkpoint'] and a['events']==b['events'],'output')
            for u,v in zip((a,b),p['arms']):
                require(all(u[k]==v[k] for k in ('cycles','retired','custom','events')),'cycle table')
            rows.append([a['cycles'],b['cycles'],b['custom']])
        require(len(rows)==6 and rows[:3]==rows[:1]*3 and rows[3:]==rows[3:4]*3,'replicates')
        out['strict'][label]=rows[::3]
    out['selection']={k:v['cycles'] for k,v in D('h1/base')['selection'].items()}
    pre=D('closed/first')
    g1=D('closed/parent')
    g2=D('closed/child')
    nxt=g1['next']
    for rec,t in [(pre,'closed/first/try0'),(nxt,'closed/parent/try0/search')]:
        a,b=arms(t)
        require(a['events']==b['events'] and not a['custom'] and
                digest(z.read(t+'/state'))==rec['search']['checkpoint'],'same fork')
        ws={tuple(w):n for w,n in rec['words']}
        require([list(x) for x in verify_choice(b,ws)]==rec['plan'],'ordered exhaustive scores')
        if rec is pre:
            require(a==b,'sham')
        else:
            raw=z.read(t+'/ops1.bin')
            hits=0
            for start,stop,pc,w,x,y,r in struct.iter_unpack('<7I',raw):
                require(start<stop and g1['code'][(pc-BASES[1])//4]==w and
                        evaluate(g1['units'][0]['expr'],x,y,[])==r,'transaction')
                hits+=stop<=b['stamps'][-8][2]
            require(0<hits==b['stamps'][-8][-1],'live operation')
    tests={}
    for label in ['strict','mirror']:
        v,w=arms('closed/parent/try0/'+label)
        x,y=arms('closed/child/try0/'+label)
        require(v['events']==w['events']==x['events']==y['events'] and w['cycles']==x['cycles'],'validation')
        tests[label]=[u['cycles'] for u in (v,w,y)]
    same=all(next(group for t,group in pre['types'] if t==tok)[0]['expr']==g2['units'][i]['expr']
             for i,tok in enumerate(pre['ranked'][:2]))
    gate=all(100*y<=99*x for _,x,y in tests.values())
    require(J('closed/loop.json')==dict(same_plan=same,eligible=True,qualified=gate),'decision')
    out['loop']=dict(plans=len(b['events'])-8,cycles=[a['cycles'],b['cycles']],hits=hits,
        first=[a['first'],b['first']],emission=[[v[2] for v in u['stamps'] if v[0]==3] for u in (a,b)],
        custom=b['custom'],tests=tests,qualified=gate,same=same)
    controls=J('closed/controls.json')
    for name,row in controls.items():
        t='closed/control/'+name+'/try0/'
        rec=arms(t+'hardware')+arms(t+'software')
        require([a['cycles'] for a in rec]==row[:4] and all(a['events'][-1]==[7,row[-1]] for a in rec),
                'software controls')
    out['controls']=controls
    eg=J('engine/grid.json')
    pg=J('prune/grid.json')
    raw_engine={}
    comp={}
    for label,q,ws in list(streams())+list(fresh()):
        score=coverage(ws,3)['score']
        if label in eg:
            a,b=arms('engine/'+label+'/try0')
            require([a['cycles'],b['cycles']]==[eg[label]['baseline'],eg[label]['optimized']],'engine')
            verify_choice(a,ws)
            check(b,ws,score,4)
            if q:raw_engine[label]=[a['cycles'],b['cycles']]
        stats=[]
        for i in (0,2,4):
            for j,v in enumerate(arms(f'prune/{label}/try0/{i}')):
                stats.append(check(v,ws,score,(i+j)%5))
        require(stats[0]==stats[-1] and stats[:5]==pg[label]['stats'] and pg[label]['score']==score,'pruning')
        if label.startswith('n'):comp[label]=[s[0] for s in stats[:5]]
    require(len(raw_engine)==len(comp)==80 and len(pg)==174 and len(eg)==94,'panel')
    out['engine']=dict(effect=difference(raw_engine,0,1),changed=sum(eg[t]['changed'] for t in raw_engine))
    out['prune']={}
    for q in (0,3,5,8,16):
        panel={k:r for k,r in comp.items() if not q or pg[k]['q']==q}
        out['prune'][str(q)]={str(i)+str(j):difference(panel,i,j) for i,j in [(0,1),(1,2),(0,3),(0,4)]}
    grids=J('scale/grid.json')
    require(len(grids)==35 and sum(r['N'] for r in grids)==70000,'unweighted grid')
    for r in grids:
        log=z.read("scale/q%dc%d/try0/trial.out"%(r['q'],round(4*r['c']))).decode()
        require(r==summary(log,r['q'],r['n'],r['c'],r['N']),'unweighted cell')
    out['scale']=grids
    cfg=json.load(open('shared/weighted.json'))
    grid=J('wstudy/grid.json')
    require(set(map(int,grid))==set(cfg['alphabets']),'weighted grid')
    for q,r in grid.items():
        log=z.read(f'wstudy/q{q}/try0/trial.out').decode()
        require(r==analyze(log,cfg['trials'],cfg['weight_denominator'],cfg['fractions_thousandths'],r['n']),'weighted cell')
    out.update(weighted=grid,peaks=[extrema(j) for j in (3,4)])
    return out


def audit():
    require(sha(ARCHIVE)==ARCHIVE.with_suffix('.sha256').read_text().split()[0],'archive digest')
    with zipfile.ZipFile(ARCHIVE) as z:return scan(z)


if __name__=='__main__':
    result=audit()
    table=Path('shared/results.json')
    if '--save' in sys.argv:save(table,result)
    require(json.loads(table.read_text())==result,'published table')
    print('Verified',result['entries'],'files,',result['commands'],'measured stages')
    print(result['loop'])
    print('Support elimination',result['prune']['0']['01'])
