"""Produce a standalone, file://-safe replay. Every step is a logged monitor event."""
from pathlib import Path
from itertools import combinations
import zipfile,json,sys
from .audit import audit
from .migration_archive import audit as migration
from .export import ARCHIVE
from tools.record import require


def build():
    records=audit()
    other=migration()
    with zipfile.ZipFile(ARCHIVE) as z:
        p='closed/parent/try0/'
        def rows(i):
            return [list(map(int,l.split()[1:])) for l in
                    z.read(p+f'search/arm{i}.out').decode().splitlines() if l.startswith('E ')]
        s=json.loads(z.read('closed/parent/complete.json'))['next']
        signals=json.loads(z.read(p+'witness.json'))['signal']
        bits={v['name']:int(v['data'][0],2) for v in signals if 'data' in v}
        require(bits==dict(a=0,b=1<<29,op=43),'recheck fault details')
        data=dict(logs=[rows(0),rows(1)],checkpoint=s['search']['checkpoint'],plans=list(combinations('ABCDEFGH',3)),
                  loop=records['loop'],designs=other['designs'])
    base=Path('shared/demo.template.html').read_text()
    rendered=base.replace('/*LOG*/',json.dumps(data,separators=(',',':')))
    html=Path('shared/replay.html')
    if '--write' in sys.argv:html.write_text(rendered)
    require(html.read_text()==rendered,'stale demo')
    print('Standalone replay verified')


if __name__=='__main__':build()
