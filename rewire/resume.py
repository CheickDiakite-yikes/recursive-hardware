"""Same frozen loop. Limit a failed task generator to its own lineage."""
from .build import (FILES,sha,stage,firmware,location,build,initial,job,play,require,save,Path,sys)
from .study import params

def experiment(root,seed,n,steps,seeds,limit):
    inputs={f:sha(f) for f in FILES}
    f=stage(root,'fw',firmware,inputs)
    fw=(location(root,'fw',f)/'guest.bin').read_bytes()
    ctl=stage(root,'fixed',lambda r:build(r,None,seeds),dict(inputs,seeds=seeds))
    control=location(root,'fixed',ctl)/'obj/Vsystem'
    for i in range(n):
        rows=initial(seed,i)
        machines={0:control}
        graphs=[rows]
        accepted=[]
        for g in range(steps+1):
            results=[]
            plans=['f'] if g==0 else ['w','f']+[str(a) for a in range(1,g)]
            from .model import rand
            rand(seed+'order',i,g).shuffle(plans)
            for label in plans:
                fixed=label=='f'
                age=int(label) if label.isdigit() else 0
                exe=control if fixed else machines[g-age]
                key=f'l{i}g{g}'+label
                try:
                    task=job(seed,i,g+1,rows,fixed)
                except ValueError as error:
                    if str(error)!='not enough distinct candidates':raise
                    save(root/f'stop{i}.json',dict(index=i,g=g,rows=rows,reason=str(error),attempts=2000))
                    print('NO JOB',i,g,error,flush=True)
                    break
                if age:task.update(older=accepted[-age:],physical=graphs[-1-age])
                rec=stage(root,key,lambda r:play(r,task,exe,fw,limit),
                          dict(inputs,seed=seed,task=task,exe=sha(exe),limit=limit))
                results.append(rec)
                print(key,rec['tried'],rec['total'],[rec['stats'][str(k)]['search'] for k in range(3)],flush=True)
            if not results:break
            require(all(t['next']==results[0]['next'] and t['gate']==results[0]['gate'] for t in results),'different successor')
            if g<steps:
                winner=results[plans.index('w' if g else 'f')]
                rows=winner['next']
                accepted.append(winner['gate'])
                graphs.append(rows)
                key=f'chip{i}_{g+1}'
                board=stage(root,key,lambda r:build(r,rows,seeds),dict(inputs,rows=rows,seeds=seeds))
                machines[g+1]=location(root,key,board)/'obj/Vsystem'


if __name__=='__main__':
    p,seed=params()
    experiment(Path(sys.argv[1]),seed,p['lineages'],p['stages'],p['placements'],p['deadline'])
