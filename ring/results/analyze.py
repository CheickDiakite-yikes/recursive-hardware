"""Describe fixed-work costs, placements, deadlines and separate deployment scenarios."""
import csv,sys,math,statistics,json
from pathlib import Path
from collections import defaultdict,Counter
from statistics import mean,median
from ring.results.audit import Archive,audit,schedules,name,require,sha,sha_bytes
from ring.packed.study import save,load

def table(path,rows):
    keys=list(dict.fromkeys(k for r in rows for k in r))
    with path.open('w',newline='') as f:
        out=csv.DictWriter(f,fieldnames=keys,lineterminator='\n')
        out.writeheader()
        out.writerows(rows)

def grouped(rows):
    by=defaultdict(list)
    for r in rows:by[r['stage']].append(r)
    return by

def fixed(rows):
    if not rows:return {}
    total=lambda k:sum(r[k] for r in rows)
    c=total('cycles_on')
    sw=total('software')
    f=total('bank')
    return dict(n=len(rows),on=c,software=sw,bank=f,sw_reduction=1-c/sw,bank_reduction=1-f/c,
                bank_faster=sum(r['bank']<r['cycles_on'] for r in rows),
                staged_faster=sum(r['bank']>r['cycles_on'] for r in rows))

def stage_summary(rows):
    n=len(rows)
    if not n:return dict(n=0)
    placed=[r for r in rows if r['eligible']]
    reasons=Counter(v for r in rows for v in r['reasons'])
    s=dict(n=n,prior_ok=sum(r['prior_ok'] for r in rows),local_ok=sum(r['local_ok'] for r in rows),
        eligible=len(placed),reasons=dict(reasons),teacher_hits=sum(r['right'] for r in rows),
        admitted_teacher_hits=sum(r['right'] for r in placed),fixed=fixed(rows),admitted_fixed=fixed(placed),
        successes=sum(r['success_on'] for r in rows),bank_success=sum(r['bank_success'] for r in rows))
    if rows[0]['stage']:
        s.update(off_success=sum(r['success_off'] for r in rows),off=sum(r['cycles_off'] for r in rows),
            off_fixed_reduction=1-s['fixed']['on']/sum(r['cycles_off'] for r in rows),
            on_only=sum(r['success_on'] and not r['success_off'] for r in rows),
            off_only=sum(r['success_off'] and not r['success_on'] for r in rows),
            both_fail=sum(not r['success_on'] and not r['success_off'] for r in rows),
            slower=sum(r['cycles_on']>r['cycles_off'] for r in rows),mean_effect=mean(r['effect'] for r in rows),
            mean_conditional=mean(r['effect'] for r in placed) if placed else None,
            common_faster=sum(r['cycles_on']<r['cycles_off'] for r in rows))
    if placed:
        h=[r['held']['cycles'] for r in placed]
        t={k:sum(v[k] for v in h) for k in ('child','parent','software','bank')}
        s.update(validation_median=median(r['gain'] for r in placed),held=t,
          held_bank_faster=sum(v['bank']<v['child'] for v in h),
          held_gain=1-t['child']/t['parent'],held_sw_reduction=1-t['child']/t['software'],
          held_worse=sum(v['child']>v['parent'] for v in h),
          held_under_threshold=sum(v['child']*100>v['parent']*95 for v in h))
    return s

def aggregate(a,out,bundle,bench=None):
    report=audit(a)
    cfg=a.cfg
    seq=schedules(cfg)
    out.mkdir(exist_ok=True,parents=True)
    receipts={k:a.get(k+'/done.json') for k in a.keys}
    costs=defaultdict(Counter)
    ledger=[]
    for folder,e in a.cost():
        k=e['stage']
        what='pnr' if k.startswith('pnr') else k
        if not folder.startswith(('cores/','firmware/')):what='boot' if k=='boot' else 'simulation'
        costs[folder][what]+=e['wall_s']
        ledger.append(dict(folder=folder,command=k,kind=what,utc=e['utc'],wall_s=e['wall_s'],
                           maxrss=e['peak_rss_bytes'],exit=e['exit'],sha=e['stdout_sha']))
    table(out/'host.csv',ledger)
    host={k:sum(v[k] for v in costs.values()) for k in sorted({k for v in costs.values() for k in v})}
    host.update(peak_child_bytes=max(r['maxrss'] for r in ledger),
                step_wall_s=sum(s['wall_s'] for s in a.steps),step_bytes=sum(s['bytes'] for s in a.steps))
    routed=[]
    for key,c in a.cores.items():
        folder='cores/'+key
        for r in c['routes']:
            routed.append(dict(core=key,rule_count=len(c['ids']),fits=c['fits'],placement=r['seed'],
                cells=r['TRELLIS_COMB'],ff=r['TRELLIS_FF'],ram=r['DP16KD'],mult=r['MULT18X18D'],alu=r['ALU54B'],
                mhz=r['mhz'],critical_ns=1000/r['mhz'],rtl=c['rtl_sha']))
    table(out/'routes.csv',routed)
    def clock(k):return median(r['mhz'] for r in a.cores[k]['routes'])
    def setup(k):
        t=costs['cores/'+k]
        return a.cores[k]['codegen_s']+sum(t[op] for op in ('proof','synth','pnr'))
    routes={}
    for label,count in [('empty',0),('single',1),('pair',2),('triple',3),('bank',256)]:
        group=[r for r in routed if r['rule_count']==count]
        if not group:continue
        cores=set(q['core'] for q in group)
        routes[label]=dict(n=len(cores),fits=sum(a.cores[k]['fits'] for k in cores),cells_min=min(r['cells'] for r in group),
            cells_max=max(r['cells'] for r in group),mhz_min=min(r['mhz'] for r in group),mhz_max=max(r['mhz'] for r in group),
            ff_max=max(r['ff'] for r in group),ram_max=max(r['ram'] for r in group),dsp_max=max(r['mult']+r['alu'] for r in group))
    data=[]
    lines=defaultdict(list)
    raw=[]
    for r in a.rows:
        j=r['stage'];seed=r['seed']
        comp=r['prefix']+[r['proposal']]
        par=name(r['prefix'])
        child=name(comp) if len(set(comp))==len(comp) else None
        u=dict(r,right=r['proposal']==seq[seed][j],right_chain=comp==seq[seed][:j+1],
               teacher=seq[seed][j],core=par,child=child,
               parent_mhz=clock(par),bank_mhz=clock('all'),
               on_us_at_median=r['cycles_on']/clock(par),bank_us_at_median=r['bank']/clock('all'))
        if child:
            u.update(child_cells=a.cores[child]['routes'][0]['TRELLIS_COMB'],child_setup_s=setup(child))
        test=f'p{seed}/g{j}/search'
        u['host_search_wall_s']=receipts[test]['wall_s']
        for label in ['fork/fixed_on','fork/fixed_off','bank/full'] if j else ['fork/fixed_on','bank/full']:
            d=a.get(test+'/'+label+'.json')
            raw.append(dict(seed=seed,stage=j,arm=label,**d))
        data.append(u)
        lines[seed].append(u)
    table(out/'work.csv',raw)
    flat=[]
    for r in data:
        d={k:v for k,v in r.items() if k not in ('reasons','prefix','validation','held')}
        d['reasons']='|'.join(r['reasons'])
        d['prefix']='-'.join(map(str,r['prefix']))
        if 'held' in r:d.update({'transfer_'+k:v for k,v in r['held']['cycles'].items()})
        flat.append(d)
    table(out/'pairs.csv',flat)
    groups=grouped(data)
    primary=groups[1]
    credited=[r for ln in lines.values() for r in ln if r['prior_ok']]
    full=[line for line in lines.values() if len(line)==3 and line[-1]['eligible']]
    chain=[r for ln in full for r in ln]
    complete=[ln for ln in full if all(r['success_on'] for r in ln)]
    g2=[ln[2] for ln in full]
    freq=lambda rs:dict(on_us=sum(r['on_us_at_median'] for r in rs),bank_us=sum(r['bank_us_at_median'] for r in rs),
        bank_faster=sum(r['on_us_at_median']>r['bank_us_at_median'] for r in rs),n=len(rs))
    chains=dict(n=len(full),all_deadlines=len(complete),all_correct=sum(line[-1]['right_chain'] for line in full),
        all_fixed=fixed(chain),once_only_cycles=sum(ln[0]['cycles_on']+ln[1]['cycles_on']+ln[2]['cycles_off'] for ln in full),
        g2_saving=sum(r['cycles_off']-r['cycles_on'] for r in g2),
        median_placement=freq(chain),halt_at_failure=fixed(credited))
    # Counterfactual deployment. Buy the G1 core for each stream from scratch.
    # Validation, firmware and baseline infrastructure are reused for both arms.
    # Count all assigned streams, even if qualification would have stopped them.
    scenario=[]
    for r in primary:
        cost=setup(r['core'])
        saving=(r['cycles_off']-r['cycles_on'])/25e6
        scenario.append(dict(seed=r['seed'],setup_s=cost,saving_s=saving,
               zero_delay_uses=math.ceil(cost/saving) if saving>0 else 'inf',
               extra_second_uses=math.ceil((cost+1)/saving) if saving>0 else 'inf'))
    table(out/'deployment.csv',scenario)
    bill=sum(z['setup_s'] for z in scenario)
    savings=sum(z['saving_s'] for z in scenario)
    deploy=dict(setup_total_s=bill,seconds_per_round=savings,bank_setup_s=setup('all'),
        break_even=[math.ceil((bill+delay*len(scenario))/savings) if savings>0 else None for delay in [0,.01,1]],
        no_finite=sum(x['saving_s']<=0 for x in scenario))
    if bench:
        samples=load(bench)
        require(samples['spec']['archive']==sha(bundle),'native evidence')
        ns=[]
        for sample,r in zip(samples['runs'],primary,strict=True):
            seed=r['seed']
            image=a.raw(f'p{seed}/g1/search/fork/image.bin')
            require(seed==sample['seed'] and sample['same_trace'] and sample['input']==sha_bytes(image[0x6800:0x6830]),'native task')
            require(len(sample['ns_per_1000'])==9 and sample['median_ns']==median(sample['ns_per_1000'])/1000,'native median')
            ns.append(sample['median_ns'])
        deploy.update(native_median_us=median(ns)/1000,native_total_s=sum(ns)*1e-9,
            bank_at25_s=sum(r['bank'] for r in primary)/25e6,on_at25_s=sum(r['cycles_on'] for r in primary)/25e6)
    counts=Counter(k['kind'] for k in ledger)
    report.update(host=host,host_counts=dict(counts),routes=routes,chains=chains,primary_fmax=freq(primary),
        stages={str(j):stage_summary(groups[j]) for j in range(3)},deployment=deploy,
        all_fit_bank=a.cores['all']['fits'],sha=sha(bundle),
        correct_primary_chain=sum(r['right_chain'] for r in primary),
        primary_both_reject=sum(not r['eligible'] for r in primary),
        primary_both_late=sum(r['eligible'] and min(r['cycles_on'],r['cycles_off'])>r['budget'] for r in primary),
        primary_order=dict(Counter(receipts[f"p{r['seed']}/g1/search"]['result']['order'][0] for r in primary)),
        primary_correct_admitted=sum(r['right_chain'] and r['eligible'] for r in primary))
    save(out/'summary.json',report)
    return report

if __name__=='__main__':
    bundle=sys.argv[1]
    result=aggregate(Archive(bundle),Path(sys.argv[2]),bundle,*sys.argv[3:])
    print('Checked',result['verified_lineages'],'lineages.',result['primary'])
