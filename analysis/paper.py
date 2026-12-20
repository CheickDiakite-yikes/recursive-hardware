"""Generate tables and figures only after raw evidence passes the audit."""
from summary import summarize
from pathlib import Path
s,hw,rows,controls=summarize()
out=Path('paper')
def file(name,lines):
    (out/(name+'.tex')).write_text('\n'.join(lines)+'\n')
def line(*items):return ' & '.join(map(str,items))+r' \\'
def label(mask):return ['SW','P','X','PX','A','PA','XA','PXA'][mask]
def number(n):return f'{n:,}'
first=[r for r in rows if r['study']=='adaptive' and r['case'].endswith('g1')]
file('forks',[line(r['case'][1:4],label(r['parent']),label(r['winner']) if r['winner'] else '--',
                     number(r['on']),number(r['off']),number(r['fixed']),
                     f"{100*r['validation_gain']:.2f}",f"{100*r['effect']:.2f}") for r in first])
file('area',[line(label(r['mask']),number(r['comb']),r['ff'],f"{r['mhz_min']:.1f}--{r['mhz_max']:.1f}",
                   f"{r['worst_ns']:.2f}",number(r['initial']),number(r['adaptive']),f"{r['atMedian_ms']:.3f}") for r in hw])
file('outcomes',[line(r['case'][1:4],
   r'\pairbars{%.2f}{%.2f}'%(r['C_on']/900,r['C_off']/900),
   number(r['C_on']),number(r['C_off']),
   'both' if r['success_off'] else 'on only' if r['success_on'] else 'neither') for r in first])
file('cost',[line(f'{float(delay):g} s',number(n)) for delay,n in s['uses'].items()])
file('perf',[line(label(m),r'\color{teal}\rule{%.2fpt}{5pt}'%(hw[m]['adaptive']/1000),
                 number(hw[m]['adaptive']),f"{hw[m]['at25_ms']:.3f}",f"{hw[m]['atMedian_ms']:.3f}") for m in (0,1,5,6,7)])
vals=dict(Staged=number(s['totals']['staged']),Fixed=number(s['totals']['fixed6']),
          Diff=f"{100*(1-s['totals']['fixed6']/s['totals']['staged']):.2f}",
          Projected=f"{s['totals']['staged_us']/1000:.3f}",Reclocked=f"{s['totals']['fixed5_us']/1000:.3f}",
          Reversal=f"{s['totals']['fixed6_us']/1000:.3f}",Mean=f"{100*s['adaptive']['mean']:.2f}",
          Cost=f"{s['setup_s']:.3f}",Native=f"{s['native_ns']/1000:.3f}",Uses=number(s['uses']['0']),
          ProofTime=f"{s['components']['proof']:.3f}",SynthTime=f"{s['components']['synth']:.3f}",
          RouteTime=f"{sum(t for k,t in s['components'].items() if k.startswith('pnr')):.3f}")
assert all(x['fixed6']==x['fixed7']<x['staged'] and x['predict_only']<x['staged'] for x in controls)
assert s['adaptive']['ties']==s['adaptive']['on']==3 and s['adaptive']['off']==1
assert hw[1]['adaptive']-hw[5]['adaptive']==3500 and hw[5]['initial']-hw[7]['initial']==4
assert s['admitted_later']['both_failed']==3 and hw[5]['atMedian_ms']==min(h['atMedian_ms'] for h in hw)
file('values',[r'\newcommand{\val%s}{%s}'%(k,v) for k,v in vals.items()])
