"""Build the claim ledger and check paper numerals against their originating tables."""
from fractions import Fraction
from pathlib import Path
import csv,io,json,sys,subprocess
from tools.record import require

def ledger():
    s=lambda f:json.loads((Path('shared')/f).read_text())
    a=s('results.json')
    m=s('migration.json')
    d=m['designs']
    n=s('native/cost.json')
    t=a['theory']
    x=a['loop']
    entries=[]
    def add(page,claim,nums,path,base,scope,rival,cmd='make shared-full'):
        entries.append([page,claim,' | '.join(map(str,nums)),path,cmd,base,scope,rival])
    u,v=x['cycles']
    add(1,'Inherited operation reduces selection time',[f'{u-v:,}',f'{1-v/u:.2%}'],
        'evidence.zip/closed/parent/try0/search','Disabled on same core','One deterministic fork','Selection algorithm does unnecessary work')
    add(13,'Small exact incidence tests',[f"{t['unit'][k]:,}" for k in ['unit_corpora','unit_checks','extrapolation_errors']]+[f"{t['weighted']['corpora']:,}"],
        'evidence.zip/xc/enumerate.out and wstudy/census/try0/small.out','Unrestricted best score','Finite census','Outside disjoint supports the formula can fail')
    cell=lambda q:next(r for r in a['scale'] if r['q']==q and r['c']==1)
    add(13,'Useful sharing around the predicted scale',[f"{cell(512)['poisson']:.2%}",f"{cell(512)['observed']['frequency']:.1%}",
        f"{cell(512)['control']['frequency']:.2%}", f"{cell(8)['observed']['frequency']:.1%}"],
        'evidence.zip/scale/grid.json','Private triples and independent positions','2000 samples per cell with Wilson intervals','Finite alphabet effects')
    g=a['weighted']['1000']
    add(14,'Incidence and magnitude have different limits',[f"{p['alpha']:.4f}" for p in a['peaks']]+
        [f"{g['any']:.3%}",f"{g['any_limit']:.3%}",f"{g['cells'][2]['mean']:.4f}"],
        'evidence.zip/wstudy/grid.json and WEIGHTED.md','Private optimum','Continuous model and integer experiment with 4000 draws per cell','Uniform weights and growing alphabets')
    add(15,'Greedy loses after sharing',[f'{float(Fraction(f)):.2%}' for f in t['large']]+[f"{t['dictionaries'][-1]:,}"],
        'evidence.zip/s1','Exact plans and upper certificates','Constructive worst cases','Middle-pair obstruction already appears in BPE')
    add(15,'The barrier assumption matters',[f'{v:,}' for row in a['strict']['exact'] for v in row[:2]],
        'evidence.zip/h1/exact','Unmodified and unrolled software','Fixed word order, three starting values','XOR composition across boundaries')
    add(10,'Residual solver beats exhaustive lookup',[f"{a['engine']['effect']['median']:.2f}"],
        'evidence.zip/engine/grid.json','Exhaustive lookup','80 new generator draws','Comparator is weak')
    for key,name in [('01','Support vs general'),('12','Weighted vs support'),('03','Price vs general'),('04','Residual vs general')]:
        r=a['prune']['0'][key]
        add(10,name,[str(r['wins'])+'/80',f"{r['median']:.3f}x",f"{r['min']:.3f}x"],
            'evidence.zip/prune/grid.json',name,'Paired descriptive ratios across 80 other draws','Compiler choices and mix of alphabets')
    add(9,'No qualifying successor',[f'{j:,}' for tasks in x['tests'].values() for j in tasks[1:]]+
        [f"{1-x['tests']['strict'][2]/x['tests']['strict'][1]:.3%}"],
        'evidence.zip/closed/child','Parent program','One profile and its mirror','Same winner available in advance')
    add(11,'Aliasing restores useful operations',[f'{v:,}' for v in m['reuse']['support'][1:]],
        'transfer.zip and migration.zip','Literal spelling','Eight tasks on the support-filter implementation','Same code family','make transfer-full migration-full')
    add(11,'Direct selection is cheaper than renewed exhaustive search',[f'{v:,}' for v in m['planner']],
        'migration.zip/migrate/inherited/try0/select','Enabled and disabled exhaustive guest','Six aggregated pairs','No overlapping intervals','make migration-full')
    for label,v in d.items():
        add(11,label,[f"{v['cycles']:,}",f"{1-v['cycles']/v['base']:.2%}",f"{v['logic']:,}",f"{min(v['original']):.2f}"],
            'migration.zip/routes/routes.json','Support-filter software','20 tasks, initial three seeds','Number of opcodes does not price hardware','make migration-full')
    add(11,'Per-layout projected ratio',[f'{v:.3f}' for v in d['four']['ratio']+[d['four']['median']]],
        'migration.zip/routes/holdout','Four fixed shifts divided by replacement','12 placements','Estimated clocks only','make migration-full')
    add(16,'Cost of redesign',[f"{n['uses'][0]['setup']:.3f}",f"{n['uses'][0]['panels'][0]:,}"],
        'native/cost.json','Already deployed inherited pair','25 MHz serial model','Omitted switching costs','python3 -B -m shared.cost')
    add(16,'Native warmed scan and deployment estimates',[f"{n['kernel'][k]:.2f}" for k in ['median','low','high']]+
        [f"{n['scan_us']:.2f}",f"{n['uses'][3]['panels'][0]:,}"],'native/trial.out and migration.zip',
        'Logged guest against native kernel','21 blocks, 500000 calls each','Different I/O and declining block times','make shared-native')
    h=lambda path:json.loads(Path('turning',path).read_text())
    r=h('results.json')
    b=h('boxes.json')
    z=h('distance.json')
    def observed(page,claim,nums,base,scope,rival):
        add(page,claim,nums,'../turning/evidence.zip and ../turning/results.json',base,scope,rival,'make turning-full TAG=fresh')
    old=r['old']
    require(old['ties']==[4,31] and old['best']==old['bound'] and len(old['ordered'])==56,'opening')
    observed(1,'First maximum and tie',[f"Plan {j}" for j in old['ties']]+[f"{old['best']:,}"],
             'All logged plans','Retrospective reading of the parent fork','Stopping must be charged')
    pilot=r['pilot']
    observed(2,'Cost of stopping in software',[f"{j:,}" for key in ('old0','overlap0')
             for a,b0 in [pilot[key]] for j in (a,b0,abs(a-b0))]+[f"{max(old['single']):,}",f"{old['bound']:,}"],
             'Same implementation without test','Old profile and one overlap control','Post hoc ceiling and different compiler layout')
    def stamps(page,title,nums,scope):
        add(page,title,nums,'../turning/boxes.json','Best whole words',scope,
            'One slot per direct substring and free placement','python3 -B -m turning.boxes')
    stamps(3,'Printing nine cards',[b['cat']['original'],b['cat']['by_swaps'][1]['presses'],27],'Nine cards, one slot')
    stamps(4,'Three shared pairs',b['prefix_scores'],'Whole stamps are reselected at each shared count')
    stamps(5,'One better box',[b['square']['original'],b['square']['by_swaps'][-1]['presses']],'All substrings, sixteen slots')
    peak=b['square']['by_shared'][4]
    stamps(6,'Least possible peak',[b['square']['choices'],b['square']['original'],peak,peak-b['square']['original'],
            b['path'][0]['presses'],b['path'][-1]['presses']],'Every one-swap path, explicit attaining order')
    steps=r['steps']
    for i in (1,2):
        a0,a1=steps[i]['search']
        d0,d1=steps[i]['strict']
        observed(7,f'Incremental search gain {i}',[f'{a0:,}',f'{a1:,}',a0-a1,f'{1-d1/d0:.2%}'],
            'Newest disabled, older instructions retained','One checkpoint per search','Both planned in first round')
    require(steps[2]['before'][-1]==40 and [step['passes'] for step in steps]==[False,True,False,False],
            'gate or usage changed')
    observed(7,'First operation count',[f"{steps[1]['deploy_hits'][0]:,}"],
             'Original program','Strict job','One execution profile on this compiler')
    observed(8,'Cost to obtain identical code',[f"{j:,}" for j in (r['staged'],steps[0]['software'],steps[0]['direct'])],
             'Initial top three','One program, disjoint expressions','Host supplies counts and checks separability')
    observed(9,'Installed designs and timing',[f"{j:,}" for step in steps for j in
             (step['strict'][1],step['mirror'][1],step['logic'])]+[f"{step['mhz']:.2f}" for step in steps]+
             [f"{r['all_software']:,}",f"{steps[2]['software']:,}"],
             'Immediate predecessor','Same placements and clock','One lineage and one reversed workload')
    add(9,'Original reporting times',[f'{j:,}' for a0,a1 in [x['first'],[v[-1] for v in x['emission']],x['cycles']]
        for j in (a0,a1,a0-a1)]+[x['hits'],x['custom']],'evidence.zip/closed/parent/try0/search','Software','Same work','Trace costs')
    add(12,'Distance census',[f"{z['binary']['checks']:,}",z['binary']['improving']['3']],
        '../turning/distance.json','Private dictionary','Weighted binary census','Can differ at length four','python3 -B -m turning.distance')
    entries.sort(key=lambda row:row[0])
    text=io.StringIO()
    w=csv.writer(text,lineterminator='\n')
    w.writerow(['page','claim','numbers','evidence','generator','comparator','uncertainty_and_scope','alternative'])
    w.writerows(entries)
    return text.getvalue(),entries


if __name__=='__main__':
    data,rows=ledger()
    p=Path('shared/claims.csv')
    if '--write' in sys.argv:p.write_text(data)
    require(p.read_text()==data,'ledger drift')
    if '--pdf' in sys.argv:
        pages=subprocess.check_output(['pdftotext','-layout','output/pdf/shared.pdf','-']).decode().split('\f')
        require(len([p for p in pages if p.strip()])==16,'page count')
        for page,title,nums,*_ in rows:
            for num in nums.split(' | '):require(num in pages[page-1],f'{title}, page {page}, {num}')
    print(len(rows),'ledger rows checked')
