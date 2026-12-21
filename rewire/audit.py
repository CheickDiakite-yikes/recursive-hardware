"""Rebuild every economic and mechanism row from primary inputs, logs and routed artifacts."""
from pathlib import Path
from math import ceil
from statistics import mean
import csv,io,json,random,sys
from tools.record import require,sha
from .archive import Archive
from .study import BASE,params
from .device import wires,program,system
from .model import initial,job,digest,image
from .proof import spec
from .verify import verify
from bootstrap.experiment import fit


def summary(x,p):
    r=random.Random(p['bootstrap'])
    z=sorted(mean(r.choices(x,k=len(x))) for _ in range(p['replicates']))
    return [mean(x),z[249],z[9749]]


def csvfile(rows):
    out=io.StringIO()
    wr=csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator='\n')
    wr.writeheader();wr.writerows(rows)
    return out.getvalue()


def recompute(live=None):
    p,seed=params()
    e=Archive()
    hz=p['hz'];ba=p['bandwidth'];rs=p['restart_s']
    fw=e.read('fw/try0/guest.bin')
    require(digest(fw)==e.json('fw/complete.json')['firmware'],'firmware')
    overhead={}
    peak=0
    images=[];boards=[];history=[];transitions=[];allruns=[];chipset=set()
    def get(key):
        rec=e.json(key+'/complete.json')
        base=key+'/'+rec['attempt']+'/'
        events=list(map(json.loads,e.read(base+'events.jsonl').splitlines()))
        nonlocal peak
        for ev in events:
            require(not ev['exit'] and not ev.get('timeout'),'failed stage')
            name=ev['stage']
            peak=max(peak,ev['peak_rss_bytes'])
            overhead[name]=overhead.get(name,0)+ev['wall_s']
        require(len(set(ev['stage'] for ev in events))==len(events),'duplicate command')
        return rec,base,{ev['stage']:ev['wall_s'] for ev in events}
    get('fw')
    def board(key,rows):
        rec,base,wall=get(key)
        rtl=wires(rows) if rows is not None else program()
        require(rec['rtl']==digest(rtl.encode()) and e.read(base+'extension.v').decode()==rtl,'RTL lineage')
        require(e.read(base+'system.v').decode()==system() and e.read(base+'debug.v').decode()==system(True),'core')
        require(rec['net'] not in chipset,'same synthesis')
        chipset.add(rec['net'])
        if rows is None:
            for k in ('base','induct'):require(b'Status: PASSED' in e.read(base+k+'.out'),'sequencer proof')
        else:
            require(e.read(base+'spec.v').decode()==spec(rows),'specification')
            require(b'no model found: SUCCESS!' in e.read(base+'proof.out'),'proof')
            require(b'model found: FAIL!' in e.read(base+'mutant.out') and e.json(base+'witness.json')['signal'],'mutant')
        require([r['seed'] for r in rec['routes']]==p['placements'] and fit(rec['routes']),'placement')
        for r in rec['routes']:
            b=base+'route'+str(r['seed'])
            original=e.read(b+'.bit')
            require(digest(original)==r['bit'] and len(original)==r['bytes'],'packed image')
            images.append(r['bit'])
            physical=e.json(b+'.json')
            constraint,=physical['fmax'].values()
            require(constraint['achieved']==r['mhz'] and constraint['constraint']==25,'clock')
            require(all(r[k]==v['used'] for k,v in physical['utilization'].items()),'resources')
        if live:
            other=json.loads((live/key/'complete.json').read_text())
            require(rec['rtl']==other['rtl'] and fit(other['routes']),'live hardware')
            require(rec['routes']==other['routes'],'routing drift')
        sec=rec['generate_ns']/1e9
        full=sec+sum(v for k,v in wall.items() if k!='simulator')
        single=full-sum(wall[k+str(i)] for k in ['pnr','pack'] for i in [19,41])
        r=rec['routes'][0]
        boards.append(dict(key=key,edges=sum(x.bit_count() for x in rows) if rows else 0,cells=r['TRELLIS_COMB'],
            registers=r['TRELLIS_FF'],blocks=r['DP16KD'],dsp=r['MULT18X18D'],mhz_min=min(x['mhz'] for x in rec['routes']),
            bytes7=r['bytes'],generate_s=sec,proof_s=sum(v for k,v in wall.items() if k in ('proof','mutant','base','monitor','induct')),
            synth_s=wall['synth'],route_s=sum(v for k,v in wall.items() if k.startswith('pnr')),
            pack_s=sum(v for k,v in wall.items() if k.startswith('pack')),all_s=full,one_s=single,
            simulator_s=wall['simulator'],verilog=rec['rtl'],net=rec['net'],bit7=r['bit']))
        return boards[-1]
    ctl=board('fixed',None)
    for i in range(p['lineages']):
        graphs=[initial(seed,i)];masks=[];chips=[];bucket=[]
        stopped=None
        for g in range(1+p['stages']):
            graph=graphs[-1]
            variants=['f'] if g==0 else ['w','f']+[str(j) for j in range(1,g)]
            stage={}
            try:job(seed,i,g+1,graph,True)
            except ValueError as ex:
                require(str(ex)=='not enough distinct candidates','unexpected stop')
                stop=e.json(f'stop{i}.json')
                require(stop==dict(index=i,g=g,rows=graph,reason=str(ex),attempts=2000),'stop')
                if live:require(stop==json.loads((live/f'stop{i}.json').read_text()),'fresh stop')
                stopped=g
                break
            for label in variants:
                key=f'l{i}g{g}'+label
                age=int(label) if label.isdigit() else 0
                task=job(seed,i,g+1,graph,label=='f')
                if age:task.update(older=masks[-age:],physical=graphs[-1-age])
                rec,base,wall=get(key)
                require(e.json(base+'input.json')==task and e.read(base+'image.bin')==image(task,fw),'input')
                for f,h in rec['files'].items():require(digest(e.read(key+'/'+f))==h,'trial digest')
                observed=verify(task,fw,e.read(base+'sim.out').decode(),p['deadline'])
                require(all(rec[k]==v for k,v in observed.items()),'derived run')
                if live:
                    other=json.loads((live/key/'complete.json').read_text())
                    require(all(other[k]==v for k,v in observed.items()),'fresh run')
                stage[label]=rec
                for arm,m in rec['stats'].items():
                    allruns.append(dict(case=key,mode=arm,tries=rec['tried'],gate=rec['gate'],cycles=m['cycles'],
                        search=m.get('search',''),emit=m.get('emission',''),decision=m.get('decision',''),
                        retired=m['retired'],loads=m['loads'],stores=m['stores'],fetch=m['fetch'],
                        fused=m['ops'][0],single=m['ops'][2],writes=m['ops'][1],stalls=m['stalls']))
            require(all((q['next'],q['gate'])==(rec['next'],rec['gate']) for q in stage.values()),'lineage')
            win=stage['w'] if g else rec
            graphs.append(win['next']);masks.append(win['gate'])
            bucket.append(stage)
            if g:
                f=stage['f'];u=f['stats']['0'];v=win['stats']['0']
                z=v['ops'][0]
                require(u['ops'][0]==z,'equal fused work')
                def best(r):return min(x['emission'] for k,x in r['stats'].items() if k!='3')
                prior=stage.get('1',f)
                oldest=stage.get(str(g-1),win)
                transitions.append(dict(lineage=i,gen=g,tried=win['tried'],gate=win['gate'],fixed=u['emission'],
                    new=v['emission'],software=win['stats']['1']['emission'],warm_soft=win['stats']['1']['search'],
                    best_fixed=best(f),previous=best(prior),only_first=best(oldest),calls=z,
                    saving=u['emission']-v['emission'],decision_saving=u['decision']-v['decision'],
                    residual=u['emission']-v['emission']-z,first_place=win['total'],control=f['total'],
                    service_saving=f['stats']['3']['service']-win['stats']['3']['service']))
            if g<p['stages']:chips.append(board(f'chip{i}_{g+1}',win['next']))
        fixed=[s['f'] for s in bucket]
        fresh=[s.get('w',s['f']) for s in bucket]
        once=[s.get(str(g-1),fresh[g]) for g,s in enumerate(bucket)]
        def total(group):return sum(t['total'] for t in group)
        def best_charge(t):return 8193+t['stats']['3']['cycles']+min(t['stats'][str(m)]['cycles'] for m in range(3))
        gain=total(fixed)-total(fresh)
        elapsed=sum(x['all_s'] for x in chips)
        single=sum(x['one_s'] for x in chips)
        amount=sum(x['bytes7'] for x in chips)
        extra=amount/ba+rs*len(chips)
        setup=ctl['all_s']+ctl['bytes7']/ba+rs+overhead['compiler']+overhead['flat']
        def audit(group):return sum(x['audit_ns'] for x in group)/1e9
        gap=elapsed+extra-gain/hz
        history.append(dict(lineage=i,complete=int(stopped is None),jobs=len(bucket),builds=len(chips),
            fixed=total(fixed),wired=total(fresh),first_only=total(once),first_best=sum(map(best_charge,once)),best_fixed=sum(map(best_charge,fixed)),
            guest_saved=gain,setup_s=elapsed,one_route_s=single,bytes=amount,configuration_s=extra,
            shared_s=setup,static_s=setup+total(fixed)/hz,wired_s=setup+total(fresh)/hz+elapsed+extra,
            once_s=setup+total(once)/hz+chips[0]['all_s']+chips[0]['bytes7']/ba+rs,
            penalty_s=gap,zero_transfer_s=elapsed-gain/hz,fast_transfer_s=elapsed+amount/1e8+rs*len(chips)-gain/hz,
            one_route_ideal_s=single-gain/hz,with_validation_s=gap+audit(fresh)-audit(fixed),
            no_static_setup_s=gap+sum(t['stats']['3']['setup'] for t in fixed[1:])/hz,
            extra_queries=ceil(max(0,gap)*hz),under_cap=int(elapsed<=p['setup_s'])))
    require(len(images)==len(set(images)),'duplicate image')
    out=dict(completed=sum(x['complete'] for x in history),images=len(images),whole_cores=len(boards),
             peak_child_bytes=peak,tool_s=overhead,observed_prefix_penalty_s=summary([x['penalty_s'] for x in history],p),
             complete_only_penalty_s=mean(x['penalty_s'] for x in history if x['complete']),
             guest_saving=summary([x['guest_saved']/x['fixed'] for x in history],p),transitions={})
    for g in range(1,p['stages']+1):
        selected=[x for x in transitions if x['gen']==g]
        out['transitions'][g]=dict(n=len(selected),effect=summary([x['saving']/x['fixed'] for x in selected],p),
            previous=summary([(x['previous']-x['new'])/x['previous'] for x in selected],p),
            vs_first=summary([(x['only_first']-x['new'])/x['only_first'] for x in selected],p),
            residual=summary([x['residual'] for x in selected],p))
    return {'analysis.json':json.dumps(out,indent=2,sort_keys=True)+'\n','circuits.csv':csvfile(boards),
            'histories.csv':csvfile(history),'transitions.csv':csvfile(transitions),'runs.csv':csvfile(allruns)}


if __name__=='__main__':
    for name,content in recompute(Path(sys.argv[2]) if sys.argv[1:2]==['--live'] else None).items():
        path=BASE/name
        if '--write' in sys.argv:path.write_text(content)
        else:require(path.read_text()==content,name)
        print(name,len(content))
