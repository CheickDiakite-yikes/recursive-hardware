"""Independent marker and schedule check. No simulation or replay imports."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
import struct
from zipfile import ZipFile
from journal.crosscheck import partitions

HERE=Path('journal/longer')


def need(condition,why):
    if not condition:
        raise ValueError(why)


def inspect(trace,state,fw,parts,counts):
    # Job starts at 0x4800 after the 16-byte repeat descriptor.
    need(state.count(fw)==1,'checkpoint firmware')
    start=state.index(fw)
    need(struct.unpack_from('<4I',state,start+0x47f0)==counts,'wrong batch assignment')
    events=[tuple(map(int,line.split()[1:])) for line in trace.splitlines() if line.startswith(b'E ')]
    counters=[int(s.split()[1]) for s in trace.splitlines() if s.startswith(b'Z ')]
    need(len(counters)==2 and events[0][0:2]==(1,1) and events[-1][0:2]==(7,0),'launch')
    end=events[-1][2]+8194
    need(end==8193+sum(counters),'total ticks')
    expected=[g for g in parts for _ in range(counts[g])]
    need([event[1] for event in events if event[0]==3]==expected and
         [event[1] for event in events if event[0]==8]==expected and
         sum(event[0]==2 for event in events)==32*len(expected),'batch markers')
    rates={}
    for g in parts:
        begins=[t for tag,v,t,*_ in events if tag==3 and v==g]
        for a,b in zip(begins,begins[1:]):
            need(rates.setdefault(g,b-a)==b-a,'nonconstant repeated starts')
    return end,rates


def check(result,z):
    original=json.loads(Path('journal/device/results.json').read_bytes())
    fw=z.read('fw/guest.bin')
    jobs=result['extra']
    need(jobs==[[0,0,0],[1,1,1],[2,2,2],[103,59,17],[13,47,101]],'job census')
    names=('pen_optical','pen_semeion')
    need(set(result['cases'])==set(names),'history census')
    schedule=dict(partitions())
    need(len(schedule)==34,'schedule census')
    observed=Counter()
    for name in names:
        data=result['cases'][name]
        old=original['cases'][name]
        segments,rates={},{}
        need(set(data['paths'])==set(schedule),'schedule missing')
        for key in old['runs']:
            if key=='serial':
                continue
            kind,g,*h,span=key.split('-')
            parts=range(int(g),int(g)+int(span))
            seq=[]
            for i,extra in enumerate(jobs):
                label=f'{name}-{key}-{i}'
                counts=(1,*(1+x for x in extra))
                trace,state=(z.read(label+'/'+k) for k in ('trace','state'))
                t,spacing=inspect(trace,state,fw,parts,counts)
                seq.append(t)
                for r,k in spacing.items():
                    slot=f's-{r}-1' if kind=='s' else f'w-{r}-{h[0]}-1'
                    need(rates.setdefault(slot,k)==k,'rate drift')
                observed['launches']+=1
            segments[key]=seq
        need(segments==data['segments'] and rates==data['slopes']==old['slopes'],'reported rates')
        for path,pieces in schedule.items():
            keys=[k for _,k in pieces]
            row=data['paths'][path]
            work=[sum(segments[k][i] for k in keys) for i in range(len(jobs))]
            change=work[0]-sum(old['runs'][k][0]['ticks'] for k in keys)
            step=[rates[f's-{g}-1' if h=='P' else f'w-{g}-{h}-1'] for g,h in enumerate(path) if g]
            need(row['base_change']==change and row['measured']==work and
                 row['rates']==step and row['segments']==keys,'different bill')
            observed['paths']+=1
            for w,extra in zip(work[1:],jobs[1:],strict=True):
                need(w==work[0]+sum(i*j for i,j in zip(step,extra,strict=True)),'prediction')
                observed['increments']+=1
    need(observed==dict(launches=260,paths=68,increments=272),'coverage')
    print(dict(observed))
    return fw


def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument('path',type=Path,nargs='?',default=HERE)
    path=p.parse_args().path
    with ZipFile(path/'traces.zip') as z:
        fw=check(json.loads((path/'results.json').read_bytes()),z)
        label='pen_optical-w-0-0-4-3'
        text,state=(z.read(label+'/'+k) for k in ('trace','state'))
        counts=(1,104,60,18)
        inspect(text,state,fw,range(4),counts)
        for reason,data,values in [('swapped counts',text,(1,18,60,104)),
                                   ('lost start',text.replace(b'E 3 1 ',b'E 8 1 ',1),counts)]:
            try:
                inspect(data,state,fw,range(4),values)
            except ValueError as e:
                print('rejected',reason,str(e))
            else:
                raise ValueError('accepted '+reason)


if __name__=='__main__':
    main()
