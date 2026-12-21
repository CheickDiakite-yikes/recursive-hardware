"""Twelve untouched layouts for four matched configurations. No new workloads."""
import sys,json,zipfile,statistics
from pathlib import Path
from tools.record import Run,require,sha,save
from frontier.study import hw
from bootstrap.experiment import fit
from bootstrap.isa import read_guest
from .stage import stage
from .migration import fixed,test_set
from .transfer import BIN
from .export import ARCHIVE

NAMES=['replacement','four','two_fixed','active']
SEEDS=list(range(101,113))


def route(r,net,seed):
    rpt=r.d/'report.json'
    r.call('place','nextpnr-ecp5','--25k','--package','CABGA381','--speed','6',
           '--freq','25','--seed',seed,'--threads','1','--json',net,'--report',rpt,
           '--timing-allow-fail','--lpf-allow-unconstrained',timeout=180)
    return parse(json.loads(rpt.read_text()),seed)


def parse(rep,seed):
    f,=rep['fmax'].values()
    util={k:v['used'] for k,v in rep['utilization'].items()}
    return dict(seed=seed,mhz=f['achieved'],**util)


def summarize(recs,rows):
    results={}
    totals={}
    for name,r in recs.items():
        cases=r['matrix']['support']['rows']
        fresh={k:v for k,v in cases.items() if k.startswith('new')}
        require(len(fresh)==20 and all(v[0]==recs['inherited']['matrix']['support']['rows'][k][0]
                and v[3]==recs['inherited']['matrix']['support']['rows'][k][3] for k,v in fresh.items()),'tasks')
        totals[name]=sum(x[1] for x in fresh.values())
        prior=r['routes']
        results[name]=dict(cycles=totals[name],base=sum(x[0] for x in fresh.values()),
            hits=[sum(x[2][i] for x in fresh.values()) for i in range(len(r['units']))],
            logic=prior[0]['TRELLIS_COMB'],ff=prior[0]['TRELLIS_FF'],original=[x['mhz'] for x in prior],
            eligible=fit(prior+rows.get(name,[])),fresh=[v['mhz'] for v in rows.get(name,[])])
    replacement=results['replacement']
    for name in NAMES:
        r=results[name]
        ratios=[r['cycles']*fa/(replacement['cycles']*fb) for fa,fb in zip(replacement['fresh'],r['fresh'],strict=True)]
        require(len(ratios)==12,'seed count')
        r.update(ratio=ratios,median=statistics.median(ratios),wins=sum(x>1 for x in ratios))
    return results


def run(root):
    root=Path(root)
    parent=root.parent/'migrate'
    recs=json.loads((parent/'migration.json').read_text())
    with zipfile.ZipFile(ARCHIVE) as z:
        codes={'support':read_guest(z.read(BIN['support']+'/guest.bin'))}
    src=dict(input=sha(parent/'migration.json'),routes=sha('shared/routes.py'),design=sha('shared/migration.py'))
    for name,shifts in [('two_fixed',[2,4]),('active',[2,3,4])]:
        def compile_design(r):
            units=fixed(shifts)
            exe,v=hw(r,units)
            v.update(matrix=test_set(r,exe,units,codes,['support'],True))
            return v
        recs[name]=stage(root,name,compile_design,src)
    rows={k:[] for k in NAMES}
    for j,seed in enumerate(SEEDS):
        for name in NAMES[j%4:]+NAMES[:j%4]:
            d=(parent if name in ('replacement','four') else root)/name
            checkpoint=json.loads((d/'complete.json').read_text())
            net=d/checkpoint['attempt']/'net.json'
            require(sha(net)==checkpoint['files'][str(net.relative_to(d))],'netlist drift')
            v=stage(root/'holdout',name+str(seed),lambda r:dict(row=route(r,net,seed)),
                    dict(**src,net=sha(net),seed=seed))
            rows[name].append(v['row'])
        print(seed,[round(rows[k][-1]['mhz'],3) for k in NAMES],flush=True)
    result=summarize(recs,rows)
    save(root/'routes.json',result)
    print([(k,result[k]['median'],result[k]['wins']) for k in NAMES],flush=True)


if __name__=='__main__':run(sys.argv[1])
