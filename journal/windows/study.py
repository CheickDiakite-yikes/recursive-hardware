"""New price stress test. Keep each launch independently resumable and replayable."""
from functools import lru_cache
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from journal.device import replay, study as d
from journal.diverse import study as old
from journal.diverse.replay import pack
from journal.inputs import build
from shared.stage import stage
from tools.record import save, sha, require

HERE = Path('journal/windows')
FROZEN = HERE/'freeze.json'
N = 12


def selection():
    raw = (build.HERE/'pendigits.xy').read_bytes()
    require(build.digest(raw)==build.XY, 'coordinates')
    forbidden = set.union(*build.exclusions().values())
    seen = {build.raster(raw[i:i+16]) for i in range(0,516*16,16)} - forbidden
    require(len(seen)==512 and old.next_batches()['rows'][-1]==516, 'prior batch')
    keep, skip = [], []
    for i in range(516,build.COUNT):
        x = build.raster(raw[i*16:i*16+16])
        if x in forbidden or x in seen:
            skip.append(i+1)
            continue
        keep.append([i+1,f'{x:016x}'])
        seen.add(x)
        if len(keep)==N*96:
            break
    require(len(keep)==N*96, 'selection')
    return dict(keep=keep,skipped=skip)


def prepare():
    fw, prior, _, scope, source = old.prepare(d.HERE)
    chosen = selection()
    pins = [HERE/'PLAN.md',HERE/'study.py',Path('journal/returns.py'),
            Path('journal/lookahead/check.py'),Path('journal/diverse/replay.py'),
            Path('journal/return_check.py'),Path('output/journal/evidence.zip')]
    frozen = dict(prior=scope,files={str(f):sha(f) for f in pins},
                  selection=build.digest(build.encode(chosen)),
                  queues=[50_000,100_000,100_000], repetitions=3)
    return fw, prior, chosen, frozen, source


def process(launch):
    fw,prior,chosen,frozen,source=prepare()
    require(json.loads(FROZEN.read_bytes())==frozen,'changed protocol or sources')
    source['freeze']=sha(FROZEN)
    cases={}
    for name in old.HISTORIES:
        rates=cases[name]=[]
        for i in range(N):
            batch=[v for _,v in chosen['keep'][i*96:(i+1)*96]]
            grids=[batch[j:j+32] for j in (0,32,64)]
            inputs=d.example(dict(case=name[4:],service=[grids[0],*grids]))
            ref=d.reference(inputs)
            require(all(ref[k]==prior['cases'][name][k] for k in ('scores','history')), 'changed choices')
            row={}
            for g in (1,2,3):
                for device in 'P'+'123'[:g]:
                    serial=device=='P'
                    h=0 if serial else int(device)
                    label=f'{name}-{i+1:02}-{g}-{device}'
                    result=launch(label,source,fw,inputs,ref,serial,g,h,1,3)
                    a,b,c=result['rounds'][0]['starts']
                    require(c-b==b-a>0, 'nonconstant observed intervals')
                    row[str(g)+device]=b-a
            rates.append(row)
    return dict(selection=chosen,rates=cases,freeze=source['freeze'])


def run(root):
    root.mkdir(parents=True,exist_ok=True)
    def launch(label,source,fw,inputs,ref,serial,g,h,span,n):
        board=source['boards'][d.chip(serial,ref,h)]
        exe=Path('runs/edge-complete' if serial else 'runs/edge-v1')/board['path']
        require(sha(exe)==board['sha256'],'wrong simulator')
        if g==1 and serial:
            print(label,flush=True)
            require(sum(f.stat().st_size for f in root.rglob('*') if f.is_file())<760*1024**2,'scratch')
        key=dict(scope=source['freeze'],exe=board['sha256'],firmware=source['firmware'],label=label)
        return stage(root,label,lambda r:dict(record=d.simulate(
            r,exe,fw,inputs,ref,serial,g,h,span,n)),key)['record']
    save(root/'results.json',process(launch))
    if not (root/'traces.zip').exists():
        pack(root)
    verify(root)


def verify(base=HERE):
    used=set()
    events=[]
    with ZipFile(base/'traces.zip') as z:
        require(len(z.namelist())==len(set(z.namelist())) and
                sum(k.file_size for k in z.infolist())<128*1024**2,'layout')
        root=Path(json.loads(z.read('pen_optical-01-1-P/events.jsonl'))['command'][1]).parents[2]
        @lru_cache(maxsize=2048)
        def block(i):
            key=f'blocks/{i}'
            used.add(key)
            return z.read(key)
        def launch(label,*args):
            used.update(label+'/'+k for k in (*replay.FILES,'trace','state'))
            row,cmd=replay.trial(z,block,label,root,*args)
            events.append(cmd)
            return row
        results=process(launch)
        require(used==set(z.namelist()) and len(events)==216, 'coverage')
        require(results==json.loads((base/'results.json').read_bytes()),'result drift')
    print(len(events),'verified launches',sum(r['wall_s'] for r in events),'host seconds',
          max(r['peak_rss_bytes'] for r in events),'peak child bytes')


if __name__=='__main__':
    if sys.argv[1:]==['--freeze']:
        require(not FROZEN.exists(),'already frozen')
        save(FROZEN,prepare()[3])
    elif sys.argv[1:2]==['--run'] and len(sys.argv)==3:
        run(Path(sys.argv[2]))
    else:
        require(len(sys.argv)==1,'arguments')
        verify()
