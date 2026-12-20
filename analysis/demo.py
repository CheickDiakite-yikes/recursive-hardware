"""One replay from the portable evidence, with an optional local Verilator rerun."""
import argparse,subprocess,sys,os
from pathlib import Path
from audit import reconstruct,read,A,P,E,require
p=argparse.ArgumentParser()
p.add_argument('--live',action='store_true')
p.add_argument('--seed',type=int,default=693,choices=[228,312,441,530,693,797])
args=p.parse_args()
hw,pairs,ledger=reconstruct()
case=f'p{args.seed}_g1'
row=next(r for r in pairs if r['study']=='adaptive' and r['case']==case)
d=A/case
print('Checked saved evidence • adaptive fork',args.seed)
print('One checkpoint',read(d/'initial.json')['checkpoint'])
print('Fixed-work decisions',read(d/'fixed_on.json')['digest'])
if args.live:
    from record import Run
    from hardware import build
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        r=Run(Path(td)/'hardware')
        exe=build(r,row['parent'])
        for k,m in [('on',row['parent']),('off',0)]:
            for phase,b in [('fixed',2000000),('timed',row['deadline'])]:
                label=phase+'_'+k
                text=r.call(label,exe,d/'checkpoint',m,b)
                require(text==(d/(label+'.out')).read_text(),label+' differs')
        print('Fresh RTL simulation matched all four saved traces byte for byte.')
for k in ['on','off']:
    a=read(d/('timed_'+k+'.json'))
    print(f"{k:>3}   {a['cycles']:>6,} cycles   {a['custom']:>4} custom   ",end='')
    print('deadline' if a['winner'] is None else 'no addition' if a['winner']==0 else 'proposal '+str(a['winner']))
print('Uncensored fixed work',row['on'],'vs',row['off'])
print('Child mask',row['child'],'SAT passed, all three routes fit. Validation gain %.3f%%.'%(100*row['validation_gain']))
print('Charged difference %.2f%% of B.'%(100*row['effect']))
print('Fixed XOR + AND counts',row['fixed'],'cycles. Prediction only',row['predict'],'cycles.')
w=read(E/'fault01/fault.json')
vals={s['name']:int(s['data'][0],2) for s in w['signal'] if 'data' in s}
x,y=vals['x'],vals['y']
require((x&y).bit_count()!=(x|y).bit_count(),'fault not detected')
print(f"Fault witness {x:08x} and {y:08x} • AND count {(x&y).bit_count()}, faulty OR count {(x|y).bit_count()}.")
