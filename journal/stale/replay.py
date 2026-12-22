"""Pack or audit the 72 intermediate launches, including all instructions and predictions."""
from argparse import ArgumentParser
from functools import lru_cache
import json
from pathlib import Path
from zipfile import ZipFile

from journal.device import replay, study
from pulse.receipts import write
from tools.record import require, sha
from journal.diverse import study as diverse
from . import study as stale


def pack(root):
    blocks = {}
    path = root/'traces.zip'
    partial = root/'traces.partial'
    require(not path.exists(),'archive exists')
    labels = sorted(f for f in root.iterdir() if f.is_dir())
    require(len(labels)==72,'trial count')
    with ZipFile(partial,'x') as z:
        for base in labels:
            label = base.name
            m = json.loads((base/'complete.json').read_bytes())
            run = base/m['attempt']
            require({str(f.relative_to(base)):sha(f) for f in run.iterdir() if f.is_file()}
                    == m['files'],'raw files')
            for key in ('state','events.jsonl'):
                write(z,label+'/'+key,(run/key).read_bytes())
            write(z,label+'/complete.json',(base/'complete.json').read_bytes())
            write(z,label+'/trace',replay.encode((run/'sim.out').read_bytes(),blocks))
        for block,key in blocks.items():
            write(z,'blocks/'+str(key),block)
    require(partial.stat().st_size<8*1024**2,'archive budget')
    partial.rename(path)
    print(path.stat().st_size,sha(path),flush=True)


def review(path=stale.HERE,base=study.HERE,earlier=diverse.HERE):
    expected = json.loads((path/'results.json').read_bytes())
    used,events = set(),[]
    with ZipFile(path/'traces.zip') as z:
        require(len(z.namelist())==len(set(z.namelist())) and
                sum(i.file_size for i in z.infolist())<100*1024**2,'archive layout')
        root = Path(json.loads(z.read('pen_optical-01-2-W1/events.jsonl'))['command'][1]).parents[2]

        @lru_cache(maxsize=2048)
        def block(k):
            key = f'blocks/{k}'
            used.add(key)
            return z.read(key)

        def launch(label,sources,fw,*args):
            used.update(label+'/'+key for key in (*replay.FILES,'trace','state'))
            row,event = replay.trial(z,block,label,root,sources,fw,*args)
            events.append(event)
            return row

        result = stale.process(base,earlier,launch)
        require(used==set(z.namelist()) and len(events)==72,'incomplete experiment')
        require(result==expected,'results mismatch')
    print(len(events),'commands',sum(e['wall_s'] for e in events),'simulator seconds',
          max(e['peak_rss_bytes'] for e in events),'largest child bytes')
    return result


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path,nargs='?',default=stale.HERE)
    p.add_argument('--base',type=Path,default=study.HERE)
    p.add_argument('--earlier',type=Path,default=diverse.HERE)
    p.add_argument('--pack',action='store_true')
    a = p.parse_args()
    if a.pack:
        pack(a.root)
    review(a.root,a.base,a.earlier)


if __name__=='__main__':
    main()
