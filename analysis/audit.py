"""Reconstruct the tables from event lines, routing reports, and oracle checks."""
import csv,sys,json,hashlib,math,statistics,struct
from pathlib import Path
sys.path[:0]=['tools','adaptive']
from record import sha,require
from oracle import SMOKE,verify
from run import solve,scores
from hardware import generate
E=Path('evidence')
P=E/'pilot01';A=E/'adapt01';K=E/'controls01'
def read(p):return json.loads(p.read_text())
def lines(p):return [json.loads(s) for s in p.read_text().splitlines()]
def verify_files():
    hashes=read(E/'hashes.json')
    for name,v in hashes.items():require(sha(E/name)==v['sha256'],name)
    for name,v in read(P/'sources.json').items():require(sha(name)==v,name)
    for name,v in read(A/'inputs.json').items():require(sha(E/name[5:] if name.startswith('runs/') else name)==v,name)
    require(sha(E/'start/public.v')==sha('fixtures/qimeng-bit88/published.v'),'public file')
    for p in (E/'start/native').glob('*.exit'):require(int(p.read_text())==0,'replay')
    require('SUCCESS!' in (E/'miter01/okxor.out').read_text() and 'FAIL!' in (E/'miter01/badxor.out').read_text() and 'mutant = 1' in (E/'miter01/replay.out').read_text(),'miter')
    require('DONE (PASS' in (E/'formal01/sby.out').read_text(),'bounded integration')
    for k in ('stall','dead'):
        require('DONE (FAIL' in (E/f'fault01/{k}.out').read_text(),'negative BMC')
    require('FAIL!' in (E/'fault01/sat.out').read_text(),'negative contract')
    for p in E.rglob('events.jsonl'):
        for h in lines(p):
            f=str((p.parent/(h['stage']+'.out')).relative_to(E))
            v=hashes[f]
            require(h['exit']==0 and v.get('local_sha256',v['sha256'])==h['stdout_sha'],f)

def read_hw(m):
    d=P/f'core{m}/attempt0'
    require((d/'extension.v').read_text()==generate(m) and 'SUCCESS!' in (d/'proof.out').read_text(),'proof')
    cfg=read(Path('protocol/pilot.json'))
    clocks=[];areas=[]
    for seed in cfg['placements']:
        r=read(d/f'route{seed}.json')
        u={k:r['utilization'][k]['used'] for k in cfg['limits']}
        f,=r['fmax'].values()
        require(all(u[k]<=lim for k,lim in cfg['limits'].items()) and f['achieved']>=cfg['min_clock_MHz'] and f['constraint']==25,'cap')
        clocks.append(f['achieved']);areas.append(u)
    require(areas.count(u)==3,'placement utilization')
    return dict(mask=m,comb=u['TRELLIS_COMB'],ff=u['TRELLIS_FF'],bram=u['DP16KD'],dsp=u['MULT18X18D'],
                mhz_min=min(clocks),mhz_median=statistics.median(clocks),mhz_max=max(clocks),worst_ns=1000/min(clocks))

def parse(text,mode):
    ev=[];times=[];ops=[];ms=[]
    for row in text.splitlines():
        k,*fields=row.split();values=list(map(int,fields))
        if k=='E':
            i,v,t=values;ev.append((i,v)); times.append(t)
        elif k=='X':
            t,u,pc,op,x,y,z,d=values
            require(t<u and d and op&mode and op in (1,2,4) and z=={1:x,2:x^y,4:x&y}[op].bit_count(),'retirement')
            ops.append(op)
        elif k=='M':ms.append(values)
        else:raise ValueError('invalid trace')
    m,=ms
    c,start,end,ret,acc,custom,reads,writes,fetch,stalls=m
    require(times and times[0]==0 and times==sorted(set(times)) and times[-1]<=c and
            end-start==c>0 and 0<ret<=c and fetch>0 and acc==custom==len(ops) and not stalls,'timing or progress')
    return ev,times,m,ops

def check(d,label,adaptive,mode):
    meta=read(d/'initial.json')
    ts=meta['tasks'];n=len(ts);known=meta['inherited']
    require(sha(d/'checkpoint')==meta['checkpoint'] and sha(d/'image.bin')==meta['image'],'checkpoint mismatch')
    image=(d/'image.bin').read_bytes()
    require(list(struct.unpack_from('<'+'I'*(n+1),image,0x6800))==[n,*ts] and struct.unpack_from('<I',image,0x68f8)[0]==known,'image')
    ev,times,m,ops=parse((d/(label+'.out')).read_text(),mode)
    require(ev[-1][0]==7 and m[0]==times[-1],'unfinished')
    if adaptive:
        x=35*n;y=175*sum(solve(t)[1] for t in ts)
        require(ev==[(2,0)]+[(3,solve(t)[0]) for t in ts]+scores(x,y,known),'answer/score')
    else:
        x=35*n;y=175*n;verify([(1,0)]+ev,ts,known)
    require(ops.count(2)==(x if mode&2 else 0) and ops.count(4)==(y if mode&4 else 0)
            and ops.count(1)==((x*(not mode&2)+y*(not mode&4)) if mode&1 else 0),'instruction counts')
    return ev,times,m

def reconstruct():
    verify_files()
    hw=[read_hw(i) for i in range(8)]
    rows=[];ledger=[]
    for p in sorted(E.rglob('events.jsonl')):
        for e in lines(p):
            ledger.append(dict(run=str(p.parent.relative_to(E)),stage=e['stage'],wall_s=e['wall_s'],rss=e['peak_rss_bytes'],command=' '.join(e['command'])))
    for adaptive,root in [(False,P),(True,A)]:
        orig=read(root/'report.json')
        B=orig['deadline' if adaptive else 'budget']
        require(B==(180000 if adaptive else 140000),'B')
        key='adaptive' if adaptive else 'initial'
        for m in range(8):
            path=root/f'val{m}'
            ev,_,met=check(path if adaptive else path/'attempt0','run',adaptive,m)
            cycles=met[0]
            require(cycles==(orig['validation'][str(m)] if adaptive else orig['metrics'][str(m)]['cycles']),'validation')
            hw[m][key]=cycles
            if adaptive:
                hw[m].update(at25_ms=cycles/25000,atMedian_ms=cycles/hw[m]['mhz_median']/1000)
        for a in orig['cases' if adaptive else 'pairs']:
            case=a['case'];m=a['parent'];w=a['winner'];prev=a['previous']
            d=root/case if adaptive else root/case/'attempt0'
            if case.endswith('g1'):
                parent_dir=root/(case[:-1]+'0')
                g0=check(parent_dir if adaptive else parent_dir/'attempt0','run',adaptive,0)
                require(g0[0][-1]==(7,m) and prev==0,'parent choice')
            else:
                preceding=next(z for z in rows if z['study']==key and z['case']==case[:-1]+'1')
                require(preceding['parent']==prev and preceding['child']==m,'lineage')
            gain=1-hw[m|w][key]/hw[m][key]
            good=w!=0 and gain>=.02
            row=dict(study=key,case=case,parent=m,winner=w,child=m|w,validation_gain=gain,accepted=int(good),deadline=B)
            same=[]
            for side,mode in [('on',m),('off',prev)]:
                ev,times,met=check(d,'fixed_'+side,adaptive,mode)
                same.append(ev)
                timed,stamps,mt,ops=parse((d/f'timed_{side}.out').read_text(),mode)
                require(timed==[v for v,t in zip(ev,times) if t<=B] and stamps==[t for t in times if t<=B] and
                        mt[0]==min(B,met[0]) and ev[-1]==(7,w),'deadline or winner')
                row[side]=met[0];row['custom_'+side]=met[5]
                row['success_'+side]=int(good and met[0]<=B)
                row['C_'+side]=met[0] if row['success_'+side] else B
                require(row['C_'+side]==a['C'][side] and met[0]==a['fixed'][side],'charged')
            require(same[0]==same[1],'semantic drift')
            row['effect']=(row['C_off']-row['C_on'])/B
            if adaptive:
                fix,_,mf=check(K/('fixed_'+case),'run',True,6)
                pred,_,mp,_=parse((K/('predict_'+case)/'test.out').read_text(),0)
                require(fix==same[0] and pred==[same[0][0]]+same[0][-6:],'control')
                row.update(fixed=mf[0],predict=mp[0])
            else:
                pred,_,mp,_=parse((A/('skip_'+case)/'run.out').read_text(),0)
                require(pred==[same[0][0]]+same[0][-6:],'shortcut')
                row.update(fixed='',predict=mp[0])
            rows.append(row)
    for name,data in [('pairs',rows),('hardware',hw),('host',ledger)]:
        with open('analysis/'+name+'.csv','w',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=list(data[0]));writer.writeheader();writer.writerows(data)
    return hw,rows,ledger

if __name__=='__main__':
    hw,rows,ledger=reconstruct()
    print('Checked',len(rows),'pairs,',len(hw),'designs,',len(ledger),'commands.')
