"""Verify the latency traces against the zero-delay anchors and aggregate by delay."""
import math,sys,json
from statistics import mean,median
from zipfile import ZipFile
from pathlib import Path
from ring.results.archive import Archive,require,sha,sha_bytes
from ring.latency.run import DELAYS
from ring.packed.study import save
from ring.results.analyze import table

def summary(study,delay):
    a=Archive(study)
    z=ZipFile(delay)
    load=lambda n:json.loads(z.read(n))
    identity=load('inputs.json')
    for p,h in identity.items():
        require(h==sha(study if p.endswith('.zip') else p),'latency source drift')
    expected=[r for r in a.rows if r['stage']==1]
    rows=load('records.json')
    require(len(rows)==len(expected)*(len(DELAYS)+1),'incomplete latency grid')
    index={(r['seed'],r['mode'],r['extra']):r for r in rows}
    require(len(index)==len(rows),'duplicate simulation')
    gaps=[];cross=[];total=0
    for r in expected:
        s=r['seed'];k=f'p{s}/'
        done=load(k+'done.json')
        for mode,d in [(1,x) for x in DELAYS]+[(0,64)]:
            h=index[s,mode,d];total+=1
            require(h in done['records'],'latency receipt')
            arm='on' if mode else 'off'
            label=arm+str(d)+'.out'
            raw=z.read(k+label)
            require(sha_bytes(raw)==done['sha'][label],'corrupt wait replay')
            lines=raw.decode().splitlines()
            ref,_=a.trace(k+'g1/search/fork/fixed_'+arm)
            arr=[list(map(int,line.split()[1:])) for line in lines[:-2]]
            require(len(ref)==len(arr)==258 and lines[-2].startswith('G ') and lines[-1].startswith('M '),'format')
            require(all(x[:2]+x[3:]==y[:2]+y[3:] for x,y in zip(ref,arr)),'semantic change')
            err=[y[2]-x[2]-x[4]*d for x,y in zip(ref,arr)]
            require(sum(map(abs,err))==h['sum_abs_error'] and max(map(abs,err))==h['max_error'] and
                h['cycles']==arr[-1][2] and err[-1]==h['terminal_error'],'prediction')
            require([h['retirement_gaps'],h['ops'],h['waits']]==list(map(int,lines[-2].split()[1:])) and
                    h['ops']==arr[-1][4] and h['waits']==d*h['ops'],'latency modifiers')
        on=index[s,1,0]
        require(on['cycles']==r['cycles_on'] and index[s,0,64]['cycles']==r['cycles_off'],'anchor')
        gaps.append(on['retirement_gaps']-on['ops'])
        cross.append((r['cycles_off']-r['cycles_on'])/on['ops'])
    grid=[]
    sw=sum(r['cycles_off'] for r in expected)
    for d in DELAYS:
        here=[index[r['seed'],1,d] for r in expected]
        used=sum(v['cycles'] for v in here)
        grid.append(dict(delay=d,cycles=used,ratio=used/sw,reduction=1-used/sw,
               faster=sum(h['cycles']<r['cycles_off'] for h,r in zip(here,expected)),
               max_event_error=max(v['max_error'] for v in here),max_transaction_error=max(v['op_max_error'] for v in here)))
    return dict(measured=total,n=len(expected),grid=grid,anchors=sw,
      max_error=max(v['max_error'] for v in rows),max_op_error=max(v['op_max_error'] for v in rows),
      mae=sum(v['sum_abs_error'] for v in rows)/(258*len(rows)),
      restricted_saving=sum(gaps),restricted_fraction=sum(gaps)/grid[0]['cycles'],
      crossing_median=median(cross),crossing_min=min(cross),crossing_max=max(cross),
      aggregate_crossing=(sw-grid[0]['cycles'])/sum(r['issued'] for r in expected))

if __name__=='__main__':
    result=summary(sys.argv[1],sys.argv[2])
    folder=Path(sys.argv[3])
    folder.mkdir(exist_ok=True,parents=True)
    save(folder/'delay.json',result)
    table(folder/'delay.csv',result['grid'])
    print(result)
