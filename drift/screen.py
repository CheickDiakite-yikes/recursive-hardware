"""Pack lightweight engineering receipts from the feasibility sweeps."""
from pathlib import Path
import sys,json
from .units import save,sha,require
def export(base,target):
    rows=[]
    for series in ('screen','compact','challenge'):
        for source in sorted((Path(base)/series).glob('*/report.json')):
            x=json.loads(source.read_text())
            require(x['source']==sha(source.parent/'extension.v'),'RTL mismatch')
            events=[json.loads(t) for t in (source.parent/'events.jsonl').read_text().splitlines()]
            x.update(series=series,events=events)
            rows.append(x)
    require(len(rows)==20,'missing pilot')
    save(Path(target),rows)
if __name__=='__main__':export(*sys.argv[1:])
