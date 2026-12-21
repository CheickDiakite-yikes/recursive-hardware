"""Resource bounds and sensitivity checks, separate from the primary fixed-clock decision."""
import json,sys,csv
from statistics import mean
from tools.record import require
from .archive import Archive
from .study import BASE,read,params
from .audit import csvfile


def table(name):
    return list(csv.DictReader((BASE/(name+'.csv')).read_text().splitlines()))


def compute():
    e=Archive()
    cfg,_=params()
    hz=cfg['hz']
    rows=table('histories')
    done=[r for r in rows if int(r['complete'])]
    trans=table('transitions')
    designs=table('circuits')[1:]
    require(all(int(r['saving'])==int(r['calls'])==int(r['decision_saving'])+32
                and r['fixed']==r['best_fixed'] and int(r['service_saving'])==128 for r in trans),'mechanism')
    out=[];first=[];setup=[]
    for r in rows:
        i=r['lineage']
        chips=[x for x in designs if x['key'].startswith(f'chip{i}_')]
        require(r['best_fixed']==r['fixed'] and int(r['under_cap'])==1,'control')
        first.append(float(chips[0]['one_s'])-int(r['fixed'])/hz)
        work=[t for t in trans if t['lineage']==i]
        savings=sum(int(t['saving'])+int(t['service_saving']) for t in work)
        nets=int(r['guest_saved'])-savings
        require(nets==2588*len(work),'setup advantage')
        if int(r['complete']):setup.append(nets)
        for seed in cfg['placements']:
            d=dict(lineage=i,seed=seed)
            for arm in ['f','w']:
                value=0
                for g in range(int(r['jobs'])):
                    chip='fixed' if not g or arm=='f' else f'chip{i}_{g}'
                    rec=e.json(chip+'/complete.json')
                    route,=[t for t in rec['routes'] if t['seed']==seed]
                    job=e.json(f'l{i}g{g}'+(arm if g else 'f')+'/complete.json')
                    value+=job['total']/route['mhz']
                d[arm+'_us']=value
            d['guest_delta_us']=d['f_us']-d['w_us']
            d['complete']=r['complete']
            out.append(d)
    values=[x['guest_delta_us'] for x in out if int(x['complete'])]
    third=[float(r['all_s']) for r in designs if r['key'].endswith('_3')]
    scenarios={}
    for name in ['screen','dual']:
        res=read(BASE/(name+'.json'))
        spent=(res['all_extra'] if name=='screen' else res['sum_overhead'])/hz
        scenarios[name]=dict(checked_s=spent,avoid_if_only_for_search_s=[res['declared']*k-spent for k in (min(third),max(third))])
    summary=dict(mean_complete={k:mean(float(r[k]) for r in done) for k in done[0] if k not in ['lineage','under_cap','complete']},
                 matched_route_us=[min(values),mean(values),max(values)],first_only_lower_bound_s=min(first),
                 first_route_min_s=min(float(x['one_s']) for x in designs if x['key'].endswith('_1')),
                 fixed_max_s=max(int(r['fixed'])/hz for r in rows),setup_saved=mean(setup),
                 calls=sum(int(t['calls']) for t in trans),tries=sum(int(t['tried']) for t in trans),
                 third_build_s=[min(third),max(third)],scenarios=scenarios,
                 conditions=dict(guest='route-specific internal-clock estimates',control='cold reset per job',
                                 bounds='Summed guest overhead and hypothetical avoided third builds. No routed follow-up.'))
    return summary,out


if __name__=='__main__':
    data,rows=compute()
    for name,body in [('costs.json',json.dumps(data,indent=2,sort_keys=True)+'\n'),('frequencies.csv',csvfile(rows))]:
        if '--write' in sys.argv:(BASE/name).write_text(body)
        else:require((BASE/name).read_text()==body,'costs')
    print(data)
