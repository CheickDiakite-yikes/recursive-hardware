"""Run the complete C++ enumerator and check every endpoint and path from cuts."""
from collections import Counter
from math import comb
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import zlib
from bridge.check import cost_fn, initial, candidates
from .ties import inputs, overlap
from .reprice import need, HERE


def main(sample=False, output=None):
    records = json.loads(zlib.decompress((HERE/'optima.zlib').read_bytes()))
    original = json.loads(zlib.decompress((HERE/'blocks.zlib').read_bytes()))
    lines, saved = [], []
    for (key, block), row, prior in zip(inputs(),records,original,strict=True):
        need(row[:-1] == key == prior[:-1], 'row order')
        if sample and key[-1] > 2 and row[-1]['distance'] < 7:
            continue
        saved.append((block, row, prior[-1]))
        lines.append(' '.join([str(len(block)), str(key[2]), *(w.hex() for w in block)]))
    with tempfile.TemporaryDirectory() as folder:
        exe = Path(folder)/'enumerate'
        subprocess.run(['c++','-std=c++17','-O3','-Wall','-Wextra','-Werror',
                        str(HERE/'enumerate.cpp'),'-o',str(exe)],check=True,timeout=60)
        run = subprocess.run([str(exe)],input='\n'.join(lines)+'\n',text=True,stdout=subprocess.PIPE,
                             check=True,timeout=180)
    total, descending, counts = 0,0,{}
    observed = Counter()
    pairs=starts=targets=0
    distances = []
    spectrum, high = Counter(),Counter()
    for answer,(block,row,prior) in zip(run.stdout.splitlines(), saved, strict=True):
        name,n,k,i,r = row
        best,dist,tests,lo,hi,num_start,num_goal = map(int,answer.split())
        hist,_,stock = overlap(block,k,best)
        need([min(hist),max(hist),stock,sum(hist.values())] == [lo,hi,num_start,num_goal],
             (name,n,k,i,'tie or multiplicity discrepancy'))
        starts+=num_start
        targets+=num_goal
        pairs+=num_start*num_goal
        need(0<=lo<=dist and lo<=hi<=k, 'tied starts')
        distances.append([name,n,k,i,lo,hi])
        spectrum[lo,hi]+=1
        if dist>=7:
            high[lo,hi]+=1
        need([best,dist] == [r['price'],r['distance']], (name,n,k,i,'optimum',answer,r))
        need((dist==0) == (prior['status']=='optimal'), 'prior optimum')
        need(prior.get('radius',0)<=dist, 'nearest strict improvement')
        need(sum(comb(prior['shared'],j) for j in range(min(prior['distinct'],k)+1))==tests,
             'enumeration count')
        total += tests
        pool = set(candidates(block))
        start = initial(block,k)
        def read(text):
            ds = frozenset(bytes.fromhex(w) for w in text.split())
            need(len(ds)==len(text.split()) and ds <= pool,'invalid stamp')
            return ds
        goal = read(r['target'])
        price = cost_fn(block)
        need(len(goal)==len(start) and len(start-goal)==dist and price(goal)==best,'incorrect target')
        if dist>=7:
            observed[name] += 1
            need(r['status']=='path' and r['extra']==0, 'missing no-spare path')
            prev, prev_cost = start, price(start)
            for step,(val,text) in enumerate(r['trace']):
                ds = read(text)
                need(len(ds)==k and len(ds-prev)==int(step>0) and price(ds)==val, 'path')
                need(val<prev_cost if step else val==prev_cost, 'failed strict descent')
                prev,prev_cost = ds,val
            need(prev==goal and len(r['trace'])==dist+1, 'incomplete route')
            descending += 1
        else:
            need(r['status']=='covered','unexpected outcome')
        for label in (name,'total'):
            ct=counts.setdefault(f'{n}/{k}',{}).setdefault(label,Counter())
            ct['cases']+=1
            ct[str(dist)]+=1
            ct[r['status']]+=1
            if dist>=7:
                ct['path0']+=1
    if not sample:
        saved_totals = json.loads((HERE/'ties.json').read_bytes())
        need([saved_totals[key] for key in ['starts','targets','pairs']]==[starts,targets,pairs],
             'multiplicity totals')
        need(max(hi for lo,hi in spectrum)<=6,'uncovered endpoint')
        need(counts==json.loads((HERE/'optima.json').read_bytes()), 'optimum census')
        encoded = json.dumps(distances,separators=(',',':')).encode()
        if output:
            from bridge.maps import atomic
            atomic(output,zlib.compress(encoded,9))
        else:
            need(encoded == zlib.decompress((HERE/'ties.zlib').read_bytes()),'tie table')
    print(starts,'whole starts,',targets,'optimal targets,',pairs,'ordered pairs')
    print('all tied-start extremes',sorted(spectrum.items()))
    print('high distance extremes',sorted(high.items()))
    print(len(lines),'cases,',total,'shared subsets,',descending,'long strict descents',dict(observed))


if __name__=='__main__':
    main('--sample' in sys.argv,Path(sys.argv[1]) if len(sys.argv)==2 and '--sample' not in sys.argv else None)
