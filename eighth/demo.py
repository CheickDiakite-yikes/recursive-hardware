"""Package four checked routes, including the lexical EPFL distance-eight case."""
import json
from pathlib import Path
import zlib
from collections import Counter
from .witness import expand
from .ties import inputs

BASE=Path(__file__).resolve().parent


def data():
    sample=json.loads((BASE/'examples.json').read_bytes())[-1]
    info=[]
    for path in sample['paths']:
        q=path['extra']
        slots=sample['old']+[None]*q
        rows=[slots.copy()]
        for move in path['steps'].split():
            a,b=map(expand,move.split('/'))
            slots[slots.index(a)]=b
            rows.append(slots.copy())
        info.append(dict(boxes=rows,bills=path['bills'],peak=path['peak'],words=sample['words'],
                         closed=path['closed'],unit=1))
    key=['mem_ctrl',32,8,129]
    cells=next(seq for ident,seq in inputs() if ident==key)
    record=next(row[-1] for row in json.loads(zlib.decompress((BASE/'optima.zlib').read_bytes()))
                if row[:4]==key)
    boxes=[]
    for v,s in record['trace']:
        ds=s.split()
        if boxes:
            prev=boxes[-1].copy()
            old,=set(prev)-set(ds)
            new,=set(ds)-set(prev)
            prev[prev.index(old)]=new
            ds=prev
        boxes.append(ds)
    bills=[v for v,s in record['trace']]
    info.append(dict(boxes=boxes,bills=bills,peak=max(bills),
                     words=dict(Counter(w.hex() for w in cells)),closed=None,unit=2))
    return info


def render():
    return (BASE/'template.html').read_text().replace('@@JSON@@',json.dumps(data(),separators=(',',':')))


if __name__=='__main__':
    (BASE/'eighth.html').write_text(render())
