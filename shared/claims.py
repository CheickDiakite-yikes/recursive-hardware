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
    add(2,'Small exact incidence tests',[f"{t['unit'][k]:,}" for k in ['unit_corpora','unit_checks','extrapolation_errors']]+[f"{t['weighted']['corpora']:,}"],
        'evidence.zip/xc/enumerate.out and wstudy/census/try0/small.out','Unrestricted best score','Finite census','Outside disjoint supports the formula can fail')
    cell=lambda q:next(r for r in a['scale'] if r['q']==q and r['c']==1)
    add(3,'Useful sharing around the predicted scale',[f"{cell(512)['poisson']:.2%}",f"{cell(512)['observed']['frequency']:.1%}",
        f"{cell(512)['control']['frequency']:.2%}", f"{cell(8)['observed']['frequency']:.1%}"],
        'evidence.zip/scale/grid.json','Private triples and independent positions','2000 samples per cell with Wilson intervals','Finite alphabet effects')
    g=a['weighted']['1000']
    add(4,'Incidence and magnitude have different limits',[f"{p['alpha']:.4f}" for p in a['peaks']]+
        [f"{g['any']:.3%}",f"{g['any_limit']:.3%}",f"{g['cells'][2]['mean']:.4f}"],
        'evidence.zip/wstudy/grid.json and WEIGHTED.md','Private optimum','Continuous model and integer experiment with 4000 draws per cell','Uniform weights and growing alphabets')
    add(5,'Greedy loses after sharing',[f'{float(Fraction(f)):.2%}' for f in t['large']]+[f"{t['dictionaries'][-1]:,}"],
        'evidence.zip/s1','Exact plans and upper certificates','Constructive worst cases','Middle-pair obstruction already appears in BPE')
    add(5,'The barrier assumption matters',[f'{v:,}' for row in a['strict']['exact'] for v in row[:2]],
        'evidence.zip/h1/exact','Unmodified and unrolled software','Fixed word order, three starting values','XOR composition across boundaries')
    add(6,'Residual solver beats exhaustive lookup',[f"{a['engine']['effect']['median']:.2f}"],
        'evidence.zip/engine/grid.json','Exhaustive lookup','80 new generator draws','Comparator is weak')
    for key,name in [('01','Support vs general'),('12','Weighted vs support'),('03','Price vs general'),('04','Residual vs general')]:
        r=a['prune']['0'][key]
        add(6,name,[str(r['wins'])+'/80',f"{r['median']:.3f}x",f"{r['min']:.3f}x"],
            'evidence.zip/prune/grid.json',name,'Paired descriptive ratios across 80 other draws','Compiler choices and mix of alphabets')
    add(7,'No qualifying successor',[f'{j:,}' for tasks in x['tests'].values() for j in tasks[1:]]+
        [f"{1-x['tests']['strict'][2]/x['tests']['strict'][1]:.3%}"],
        'evidence.zip/closed/child','Parent program','One profile and its mirror','Same winner available in advance')
    add(7,'Aliasing restores useful operations',[f'{v:,}' for v in m['reuse']['support'][1:]],
        'transfer.zip and migration.zip','Literal spelling','Eight tasks on the support-filter implementation','Same code family','make transfer-full migration-full')
    add(8,'Direct selection is cheaper than renewed exhaustive search',[f'{v:,}' for v in m['planner']],
        'migration.zip/migrate/inherited/try0/select','Enabled and disabled exhaustive guest','Six aggregated pairs','No overlapping intervals','make migration-full')
    for label,v in d.items():
        add(8,label,[f"{v['cycles']:,}",f"{1-v['cycles']/v['base']:.2%}",f"{v['logic']:,}",f"{min(v['original']):.2f}"],
            'migration.zip/routes/routes.json','Support-filter software','20 tasks, initial three seeds','Number of opcodes does not price hardware','make migration-full')
    add(8,'Per-layout projected ratio',[f'{v:.3f}' for v in d['four']['ratio']+[d['four']['median']]],
        'migration.zip/routes/holdout','Four fixed shifts divided by replacement','12 placements','Estimated clocks only','make migration-full')
    add(8,'Cost of redesign',[f"{n['uses'][0]['setup']:.3f}",f"{n['uses'][0]['panels'][0]:,}"],
        'native/cost.json','Already deployed inherited pair','25 MHz serial model','Omitted switching costs','python3 -B -m shared.cost')
    add(9,'Native warmed scan and deployment estimates',[f"{n['kernel'][k]:.2f}" for k in ['median','low','high']]+
        [f"{n['scan_us']:.2f}",f"{n['uses'][3]['panels'][0]:,}"],'native/trial.out and migration.zip',
        'Logged guest against native kernel','21 blocks, 500000 calls each','Different I/O and declining block times','make shared-native')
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
        require(len([p for p in pages if p.strip()])==9,'page count')
        for page,title,nums,*_ in rows:
            for num in nums.split(' | '):require(num in pages[page-1],f'{title}, page {page}, {num}')
    print(len(rows),'ledger rows checked')
