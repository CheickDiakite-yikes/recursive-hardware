"""Offline audit of the post-bootstrap study and its count and cost tables."""
import csv
import io
import json
import sys
import zipfile
from functools import lru_cache
from pathlib import Path
from analysis.self_audit import Evidence,digest
from bootstrap.isa import read_guest,image,BASES,rewrite,oracle,unit
from bootstrap.experiment import parse
from tools.record import sha,require,save
from .export import ARCHIVE
from .plan import check_schedule,collapse,optimal
from .study import check_dp
from .witness import words,wrap,execution,centered,N
from .census import sweep


@lru_cache(None)
def extensions(rem,names):
    if not rem:
        return 1
    return (1+names)*extensions(rem-1,names)+extensions(rem-1,names+1)


def representatives(n):
    return sum(extensions(n-1,s) for s in [0,0,1,1,2])


class Archive(Evidence):
    def __init__(self):
        require(sha(ARCHIVE)==ARCHIVE.with_suffix('.sha256').read_text().split()[0],'archive changed')
        self.z=zipfile.ZipFile(ARCHIVE)
        require(self.z.testzip() is None,'invalid member')
        self.cores=self.forks=0

    def enumeration(self):
        data=[{k:int(v) for k,v in row.items()} for row in
              csv.DictReader(io.StringIO(self.z.read('stress/cut.out').decode()))]
        require(len(data)==12,'length coverage')
        raw=self.z.read('exhaust/census.out').decode().splitlines()
        require(len(raw)==10,'missing length')
        for n,r in enumerate(data,1):
            require(n==r['n'] and r['states']==representatives(n),'count recurrence')
            require(r['positive_budgets']==(n-1)*r['states'],'budget count')
            if n<=10:
                d=self.data(f'exhaust/tables/{n}.json')
                require(d==json.loads(raw[n-1]),'raw census')
                require(all(d[k]==r[k] for k in r if k!='triple_transitions'),'two implementations')
                if n<=6:
                    require(json.loads(json.dumps(sweep(n)))==d,'small case reproduction')
        def total(rows):
            return {k:sum(r[k] for r in rows) for k in rows[0] if k!='n'}
        return dict(by_length=data,dual=total(data[:10]),stress=total(data[10:]))

    def dp(self,prefix,code,counts,k,rec):
        s=prefix+str(k)
        prog=read_guest(self.z.read(s+'/dp.bin'))
        require(self.z.read(s+'/image.bin')==image([code,prog],code,counts),'static image')
        require(digest(self.z.read(s+'/state'))==rec['checkpoint'],'planner state')
        a=parse(self.z.read(s+'/arm0.out').decode(),self.z.read(s+'/ops0.bin'),BASES[0],
                code,[],oracle(code,counts,0))
        b=check_dp(self.z.read(s+'/arm1.out').decode(),code,counts,k)
        require(not self.z.read(s+'/ops1.bin') and rec==dict(**b,first=a,checkpoint=rec['checkpoint']),
                'planner timing or output')
        self.forks+=1

    def hardware(self):
        z=self.z
        obj=self.data('hw02/results.json')
        base=obj['base']
        for f,h in base['sources'].items():
            require(sha(f)==h,'implementation drift '+f)
        orig=read_guest(z.read('hw02/base/try0/guest.bin'))
        initial=base['code']
        require(orig==base['original'],'compiler image')
        check_schedule(orig,initial,base['swaps'])
        self.core('hw02/base/try0',dict(base,fits=base['eligible']))
        for name,target in [('original',orig),('scheduled',initial)]:
            t=base[name+'_task']
            p='hw02/base/try0/'+name
            prof=self.fork(p,[orig,initial],target,[1]*len(target),[])
            require(prof['arms']['0']==prof['arms']['1']==t['profile'],'schedule drift')
            for k in ([3,4] if name=='scheduled' else [3]):
                self.dp(p,target,t['profile']['profile'],k,t['dp'+str(k)])
        prof=t['profile']
        data=initial
        counts=prof['profile']
        spans=[(i,i+1) for i in range(len(initial))]
        units=[]
        rows=[]
        costs=[]
        gain=0
        steps=obj['steps']
        require(len(steps)==5,'missing generation')
        for g,a in enumerate(steps):
            p=f'hw02/g{g}/try0'
            require(a['code']==data and a['units']==units and a['weights']==counts,'lineage')
            if g:
                self.core(p,dict(a,fits=a['eligible']))
            else:
                require(base['routes']==a['routes'],'different baseline')
            require(a['eligible'],'over cap')
            test=self.fork(p+'/search',[initial,data],data,counts,units)
            require(a['search']==test,'search trace')
            slow,fast=[test['arms'][i] for i in ('0','1')]
            require(not any(slow['hits']),'activation leak')
            previous=slow
            fixed=prof
            if g:
                f=self.fork(p+'/fixed',[initial,data],initial,[1]*len(initial),units)
                fixed=f['arms']['1']
                require(f['arms']['0']==dict(prof,hits=[0]*g) and fixed['hits'][-1]>0,'fixed work')
                require(prof['retired']-fixed['retired']==gain,'wrong instruction savings')
            if g>=2:
                m=self.fork(p+'/marginal',[steps[g-1]['code'],data],data,counts,units)
                require(m['arms']['1']==fast and m['arms']['0']['hits'][-1]==0,'marginal')
                previous=m['arms']['0']
            row=dict(g=g,disabled=slow['cycles'],enabled=fast['cycles'],previous=previous['cycles'],
                     hits=fast['hits'],fixed=fixed['cycles'],retired_saved=gain,
                     cells=a['routes'][0]['TRELLIS_COMB'],min_mhz=min(y['mhz'] for y in a['routes']),
                     choices=len(test['candidates']),emission=fast['emitted'])
            if g>=3:
                static=t['dp'+str(g)]
                cover=[256*i+j-i for i,j in spans if j-i>1]
                require(gain==static['score'] and cover==static['sites'],'different optimum')
                costs.append(dict(k=g,score=gain,cover=cover,
                                  staged=prof['cycles']+sum(y['enabled'] for y in rows),
                                  inactive=prof['cycles']+sum(y['disabled'] for y in rows),
                                  static=prof['cycles']+static['cycles']))
            rows.append(row)
            if g<4:
                site=fast['emitted']
                require(site==slow['emitted'],'different decision')
                units.append(unit(data,site))
                gain+=dict(test['candidates'])[site]
                data,counts,spans=collapse(data,counts,spans,site,g)
        require(units[3]['expr']==['and',['unit0','a',0],'b'],'missing reuse')
        flat=obj['flat']
        p='hw02/flat/try0'
        self.core(p,dict(flat,fits=flat['eligible']))
        u=[unit(initial,s) for s in cover]
        program=rewrite(initial,cover,0)
        require(flat['eligible'] and flat['code']==program and u==flat['units'],'flat')
        paths=[initial,program]
        x=self.fork(p+'/fixed',paths,initial,[1]*len(initial),u)
        self.fork(p+'/search',paths,initial,prof['profile'],u)
        require(x['arms']['1']['cycles']==rows[-1]['fixed'] and
                prof['retired']-x['arms']['1']['retired']==gain,'objective not realized')
        return dict(costs=costs,rows=rows,flat_cells=flat['routes'][0]['TRELLIS_COMB'],
                    profile=prof['cycles'],swaps=base['swaps'],original_dp=t0(base))

    def adversarial(self,rule):
        p='witness01/'+rule
        r=self.data(p+'/witness-run.json')
        self.core(p,dict(r,fits=r['eligible']))
        require(r['eligible'],'ineligible')
        sol=read_guest(self.z.read(p+'/guest.bin'))
        if rule=='center':
            require(centered()==self.z.read(p+'/center.c').decode(),'wrong variant')
        data=words()
        spans=[(i,i+1) for i in range(6)]
        units=[]
        for g in range(2):
            s=p+'/s'+str(g)
            counts=[N]*len(data)
            require(self.z.read(s+'/image.bin')==image([sol,sol],data,counts),'selection image')
            cand=oracle(data,counts,g)
            top=max(v for _,v in cand)
            tied=[k for k,v in cand if v==top]
            # Closest interval midpoint to the center of the current program.
            chosen=tied[0] if rule=='first' else min(tied,key=lambda k:abs(k//256+(k%256)/2-len(data)/2))
            raw=self.z.read(s+'/arm0.out').decode().splitlines()
            ev=[tuple(map(int,l.split()[1:3])) for l in raw if l.startswith('E ')]
            require(ev==[(2,0)]+[(e,v) for pair in cand for e,v in zip((3,4),pair)]+[(7,chosen)],
                    'tie variant')
            units.append(unit(data,chosen))
            data,_,spans=collapse(data,counts,spans,chosen,g)
        paths=[wrap(words()),wrap(data)]
        require(units==r['units'] and self.z.read(p+'/image.bin')==image(paths,[],[]),'loop')
        require(digest(self.z.read(p+'/state'))==r['checkpoint'],'witness state')
        for i,path in enumerate(paths):
            hits=[sum(w&127==43 and w>>25==j for w in path)*N for j in range(2)]
            arm=execution(self.z.read(p+f'/arm{i}.out').decode(),self.z.read(p+f'/ops{i}.bin'),
                          path,BASES[i],units,hits)
            require(arm==r['arms'][i],'loop log')
        self.forks+=1
        a,b=r['arms']
        return dict(spans=[list(x) for x in spans],base=a['cycles'],cycles=b['cycles'],
                    saved=a['retired']-b['retired'],value=b['result'])

    def direct(self):
        z=self.z
        src=z.read('proof01/correct.v')
        require(b'SUCCESS!' in z.read('proof01/correct.out') and
                b'FAIL!' in z.read('proof01/mutant.out'),'unresolved proof')
        require(src.replace(b'x[24:20]',b'x[23:19]')==z.read('proof01/mutant.v'),'fault')
        for label,path in [('staged','hw02/g4/try0'),('flat','hw02/flat/try0'),
                           ('first','witness01/first'),('center','witness01/center')]:
            require(z.read(path+'/extension.v').replace(b'module extension(',
                      f'module {label}('.encode()) in src,'wrong DUT')
        ex={s['name']:int(s['data'][0],2) for s in self.data('proof01/example.json')['signal']}
        x,y=ex['x'],ex['y']
        shifts=[(y<<((x>>i)&31))&0xffffffff for i in (20,19)]
        require(shifts[0]!=shifts[1] and b'mutant detected' in z.read('proof01/simulate.out'),'witness')
        return dict(x=x,y=y,correct=shifts[0],mutant=shifts[1])


def t0(base):
    t=base['original_task']
    return t['profile']['cycles']+t['dp3']['cycles']


def audit():
    e=Archive()
    results=dict(census=e.enumeration(),hardware=e.hardware(),first=e.adversarial('first'),
                 center=e.adversarial('center'),proof=e.direct(),ledger=e.ledger())
    require(4*results['center']['saved']==3*results['first']['saved'],'loss')
    results.update(forks=e.forks,cores=e.cores)
    e.z.close()
    return results


if __name__=='__main__':
    d=audit()
    p=Path('frontier/results.json')
    if '--write' in sys.argv:
        save(p,d)
    require(json.loads(p.read_text())==d,'stale results')
    for s in ('dual','stress'):
        print(s,d['census'][s])
    print(d['hardware']['costs'])
    print(d['first'],d['center'])
    print('operand fault',d['proof'], 'forks',d['forks'],'cores',d['cores'])
