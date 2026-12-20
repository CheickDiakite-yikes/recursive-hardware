"""Derived figures and numbers. Every displayed primitive is tied to the audited bundle."""
import csv,json,math,sys
from pathlib import Path
from collections import Counter
from ring.results.archive import load,require,Archive
from ring.demo.build import cases,select
from ring.packed.study import save

D=Path('ring/paper')
T=Path('ring/tables')
def write(k,lines):
    (D/(k+'.tex')).write_text('\n'.join(lines)+'\n')
def pct(x):return f'{100*x:.2f}'+r'\%'
def num(x):return f'{x:,}'
def row(*values):return ' & '.join(str(s) for s in values)+r' \\'
def data(file):return list(csv.DictReader((T/file).open()))

def plot(records):
    # Order strictly by assigned stream. Preserve a place even for a zero.
    values=[float(r['effect'])*100 for r in records]
    top=max(20,5*math.ceil(max(values)/5))
    base=min(0,5*math.floor(min(values)/5))
    y=lambda v:14+98*(v-base)/(top-base)
    lines=[r'\setlength{\unitlength}{1pt}\begin{picture}(470,122)']
    def put(x,h,text):lines.append('\\put(%.3f,%.3f){%s}'%(x,h,text))
    for t in range(base,top+1,5):
        put(0,y(t)-2.5,r'\makebox[24pt][r]{\footnotesize '+str(t)+r'\%}')
        put(30,y(t),r'\color{pale}\rule{437pt}{0.55pt}')
    step=437/len(values)
    for j,(v,r) in enumerate(zip(values,records)):
        c='teal' if v>0 else 'rust' if v<0 else ('ink' if r['eligible']=='False' else 'gold')
        h=max(1.8,abs(y(v)-y(0)))
        put(30+j*step,min(y(v),y(0)),r'\color{'+c+r'}\rule{'+f'{step*.76:.3f}pt'+'}{'+f'{h:.3f}pt'+'}')
    for j in [0,23,47,71,95]:
        if j<len(records):put(23+j*step,1,r'\footnotesize '+str(records[j]['seed']))
    write('effects',lines+[r'\end{picture}'])

def mean_delta(s):
    m=s['primary']['censored_mean_cycles']
    return m['off']-m['on']

def generate():
    s=load(T/'summary.json')
    p=s['primary'];st=s['stages'];a=st['1'];b=st['2']
    q=s['chains'];f=q['all_fixed'];h=s['host'];cost=s['deployment'];delay=load(T/'delay.json')
    evidence=Archive('ring/evidence/study.zip')
    witness=load('ring/evidence/witness.json')
    caseset=cases(evidence)
    ex,bad=select(caseset)
    trial=next(r for r in evidence.rows if r['stage']==1 and r['seed']==ex['seed'])
    core=ex['core']
    rows=[r for r in data('pairs.csv') if r['stage']=='1']
    require(len(rows)==p['n']==96 and len(set(r['seed'] for r in rows))==96,'sample')
    require(s['all_fit_bank'],'fixed comparator invalid')
    require(ex['on'] and not ex['off'] and ex['times'][1][-1]>ex['B'],'example mismatch')
    plot(rows)
    val=dict(Mean=pct(p['mean']),Low=pct(p['ci'][0]),High=pct(p['ci'][1]),
      ClusterLow=pct(p['cluster_ci'][0]),ClusterHigh=pct(p['cluster_ci'][1]),
      Distinct=p['distinct_parents'],On=p['successes']['success_on'],Off=p['successes']['success_off'],
      One=a['on_only'],Opposite=a['off_only'],Wins=p['wins'],Losses=p['losses'],Ties=p['ties'],
      Rejected=s['primary_both_reject'],Late=s['primary_both_late'],Parent=p['parent_ok'],Eligible=p['eligible'],
      Seed=ex['seed'],First=ex['old'],Second=ex['new'],Acts=num(ex['ops'][-1]),
      AtOn=num(ex['times'][0][-1]),AtOff=num(ex['times'][1][-1]),AtBank=num(ex['times'][2][-1]),
      Gain=pct(ex['gain']),Score=ex['loss'],Runner=ex['second'],Cells=num(core['cells']),
      ExEffect=pct(ex['effect']),Hash=ex['checkpoint'][:18],Bad=bad['seed'],Explanation=bad['reason'] or 'deadline effects',
      Solved=s['correct_primary_chain'],Right=s['primary_correct_admitted'],GateCount=num(s['verified_primary_transactions']),
      OnFirst=s['primary_order'].get('on',0),Full=pct(a['off_fixed_reduction']),EligibleThird=b['eligible'],
      Next=pct(b['off_fixed_reduction']),Pairs=b['n'],NextWins=b['on_only'],AllDead=q['all_deadlines'],
      HeldLoss=a['held_worse'],Below=a['held_under_threshold'],FullCorrect=q['all_correct'],
      Chain=q['n'],Once=num(q['once_only_cycles']),Staged=num(f['on']),Bank=num(f['bank']),Sw=num(f['software']),
      Reduction=pct(f['bank_reduction']),Cheaper=f['bank_faster'],Tasks=f['n'],
      Early=pct(q['halt_at_failure']['bank_reduction']),MhzWins=s['primary_fmax']['bank_faster'],
      CoreCount=s['unique_cores'],Routes=s['host_counts']['pnr'],StepCount=s['stages'] if isinstance(s['stages'],int) else sum(x['n'] for x in st.values()),
      TaskCount=num(s['tasks']),CandidateCount=num(s['tasks']*256),Peak=f"{h['peak_child_bytes']/2**20:.1f}",
      Elapsed=f"{h['step_wall_s']/60:.1f}",Proof=f"{h['proof']:.1f}",Synth=f"{h['synth']:.1f}",
      Pnr=f"{h['pnr']:.1f}",Sim=f"{h['simulation']:.1f}",Build=f"{h['verilate']:.1f}",
      Setup=f"{cost['setup_total_s']:.1f}",Saved=f"{cost['seconds_per_round']:.4f}",
      Uses=num(cost['break_even'][0]),Short=num(cost['break_even'][1]),Long=num(cost['break_even'][2]),
      Native=f"{cost['native_median_us']:.2f}",NativeTotal=f"{cost['native_total_s']*1e3:.3f}",
      BankTotal=f"{cost['bank_at25_s']*1e3:.1f}",OnTotal=f"{cost['on_at25_s']*1e3:.1f}",
      MaxError=delay['max_error'],MaxOp=delay['max_op_error'],MAE=f"{delay['mae']:.3f}",WaitRuns=delay['measured'],
      Cross=f"{delay['aggregate_crossing']:.2f}",CrossMin=f"{delay['crossing_min']:.2f}",CrossMax=f"{delay['crossing_max']:.2f}",
      Room=pct(delay['restricted_fraction']),FaultRule=witness['rule'],FaultBefore=witness['expected'],FaultAfter=witness['wrong'],
      InputA=num(witness['inputs']['cur']),InputB=num(witness['inputs']['old']))
    compiler=load(T/'compiler.json')
    peer=load(T/'peer.json')
    val.update(PeerExact=peer['exact'],PeerUnique=peer['distinct'],PeerGap=peer['max_difference'],
       PeerCalls=num(peer['peer_uses']),PeerSaving=f"{peer['reduction']*100:.3f}"+r'\%')
    val.update(SwTuned=pct(compiler['sw_reduction']),InheritTuned=pct(compiler['inherited_reduction']),
               FixedTuned=pct(compiler['bank_reduction']),CrossTuned=pct(compiler['cross_compiler']),
               BankWins=p['successes']['bank_success'],FixedSetup=f"{cost['bank_setup_s']:.2f}",
               ChainDelta=num(q['g2_saving']),TotalCost=num(round(mean_delta(s))))
    # One fork. The vertical rule is the common deadline.
    times=[z[-1] for z in ex['times']]
    scale=305/max(times)
    diagram=[r'\setlength{\unitlength}{1pt}\begin{picture}(465,88)']
    for i,(label,c,t) in enumerate(zip(['Inherited','Software','Fixed bank'],['teal','rust','ink'],times)):
        y=57-22*i
        diagram.append(r'\put(0,%d){\small %s}\put(72,%d){\color{%s}\rule{%.3fpt}{7pt}}\put(%.3f,%d){\small %s}'%(y,label,y,c,scale*t,390,y,num(t)))
    x=72+ex['B']*scale
    diagram.append(r'\put(%.3f,6){\color{gold}\rule{1.3pt}{64pt}}\put(%.3f,75){\footnotesize 500,000-cycle limit}'%(x,x-45))
    write('fork',diagram+[r'\end{picture}'])
    folded=data('folded.csv')
    write('folded',[row(i['width'],i['delay'],num(int(i['TRELLIS_COMB'])),i['TRELLIS_FF'],f"{float(i['minimum_mhz']):.1f}",
             num(int(i['fixed'])),pct(float(i['reduction'])),i['wins']) for i in folded])
    write('budgets',[row(num(int(x['budget'])),x['on'],x['off'],x['fixed'],pct(float(x['fraction']))) for x in data('budget.csv')
                      if int(x['budget']) in (250000,500000,1000000)])
    write('values',[r'\newcommand{\v'+k+'}{'+str(v)+'}' for k,v in val.items()])
    write('placement',[row(label,str(r['fits'])+'/'+str(r['n']),str(r['cells_min'])+('--'+str(r['cells_max']) if r['cells_min']!=r['cells_max'] else ''),
             r['ff_max'],r['ram_max'],f"{r['mhz_min']:.1f}--{r['mhz_max']:.1f}") for label,k in
              [('None','empty'),('Single','single'),('Pair','pair'),('Triple','triple'),('Universal','bank')] for r in [s['routes'][k]]])
    write('stages',[row('G'+str(i+1),r['n'],r['local_ok'],r['eligible'],r['teacher_hits'],r['successes'],r['bank_success'],
          pct(r['validation_median']),pct(r['held_gain'])) for i in range(3) for r in [st[str(i)]]])
    write('wait',[row(r['delay'],num(r['cycles']),pct(r['reduction']),r['faster'],r['max_event_error']) for r in delay['grid']])
    write('work',[row(label,num(v),r'\color{'+color+r'}\rule{'+f"{220*v/f['software']:.2f}"+r'pt}{6pt}') for label,v,color in
                   [('Packed software',f['software'],'rust'),('G1 persists',q['once_only_cycles'],'gold'),
                    ('Staged',f['on'],'teal'),('Fixed universal',f['bank'],'ink')]])
if __name__=='__main__':generate()
