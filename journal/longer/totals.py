"""Recover schedule totals from all continuous launches. Keep disagreements."""
from itertools import groupby
import json
from pathlib import Path
from tools.record import require
from . import study as s

def paths():
    result=['0','P']
    for g in range(1,4):
        result=[prefix+letter for prefix in result for letter in sorted({prefix[-1],'P',str(g)})]
    require(len(set(result))==len(result)==34,'invalid census')
    return sorted(result)


def chunks(path):
    g=0
    for label,positions in groupby(path):
        n=len(list(positions))
        require(label in (str(g),'P'),'reused stale circuit')
        yield f's-{g}-{n}' if label=='P' else f'w-{g}-{g}-{n}'
        g+=n


def slot(g,h):
    return f's-{g}-1' if h=='P' else f'w-{g}-{h}-1'


def errors(totals,rates):
    return [ticks-totals[0]-sum(k*r for k,r in zip(q,rates,strict=True))
            for ticks,q in zip(totals,s.EXTRA,strict=True)]


def summarize(name,segments,spacing):
    original=s.history(name)[2]
    reference=json.loads(s.u.OUT.read_bytes())['cases'][name]
    require(set(segments)=={x[0] for x in s.d.intervals()} and
            all(len(t)==len(s.EXTRA) for t in segments.values()),'segment count')
    slopes={key:segments[key][1]-segments[key][0] for key in original['slopes']}
    segment_errors={}
    for key,serial,g,h,span in s.d.intervals():
        if key in reference['segments']:
            require(segments[key][0]==reference['segments'][key][0],'prior unequal trace mismatch')
        rates=[slopes[slot(r,'P' if serial else str(h))] if g<=r<g+span else 0
               for r in (1,2,3)]
        segment_errors[key]=errors(segments[key],rates)
    schedules={}
    for path in paths():
        keys=list(chunks(path))
        total=[sum(segments[x][i] for x in keys) for i in range(len(s.EXTRA))]
        old=sum(original['runs'][x][0]['ticks'] for x in keys)
        slots=[slot(g,path[g]) for g in (1,2,3)]
        rates=[slopes[k] for k in slots]
        prior=[original['slopes'][k] for k in slots]
        schedules[path]=dict(measured=total,base_change=total[0]-old,
                             increment_errors=errors(total,prior),new_errors=errors(total,rates),
                             rates=rates,segments=keys)
    varying=[(k,values) for k,values in spacing.items() if values!=[slopes[k]]]
    return dict(segments=segments,slopes=slopes,paths=schedules,
                segment_errors=segment_errors,spacing_mismatches=varying)


def show(name,row):
    cols=list(row['paths'].values())
    diff=[item['base_change'] for item in cols]
    errors={k:sum(bool(x) for item in cols for x in item[k]) for k in ('increment_errors','new_errors')}
    print(name,len(cols),'paths, base shifts',min(diff),max(diff),'nonzero errors',errors,
          'spacing mismatches',len(row['spacing_mismatches']),flush=True)
