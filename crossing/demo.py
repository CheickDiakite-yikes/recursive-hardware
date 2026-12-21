"""Build the offline exhibit from independently checked witnesses and guest logs."""
from pathlib import Path
import json,sys
from .frontier import trace
from .model import WORDS
from .receipts import audit
from .fork import ROWS
from tools.record import require


def label(w):
    return 'Spare '+str(WORDS.index(w)-15) if w in WORDS[16:] else w


def payload():
    rows=[]
    for r in ROWS:
        full=set(WORDS[:16])
        actions,_=trace(4,r['prefix'],[1]*16,full)
        log=[]
        for m,(g,t,c,k) in zip(r['prefix'],actions,strict=True):
            log.append([16-(m&65535).bit_count(),label(g),label(t),c])
        rows.append(dict(cost=r['cost'],path=log))
    data=json.loads(Path('crossing/all_paths.json').read_text())
    return dict(rows=rows,blocked=[r['cost'] for r in data['restricted']],pairs=audit()['pairs'])


if __name__=='__main__':
    p=Path('crossing')
    page=(p/'demo.template.html').read_text().replace('DATA_HERE',json.dumps(payload(),separators=(',',':')))
    dest=p/'sixteen.html'
    if '--check' in sys.argv:require(dest.read_text()==page,'stale exhibit')
    else:dest.write_text(page)
