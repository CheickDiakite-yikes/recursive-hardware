"""The next twelve batches. Reuse the integrated binary and simulation contract."""
from argparse import ArgumentParser
import json
from pathlib import Path
from zipfile import ZipFile

from journal.device import replay, study
from journal.inputs import build
from pulse.receipts import digest
from shared.stage import stage
from tools.record import require, save, sha

HERE = Path('journal/diverse')
HISTORIES = ('pen_optical', 'pen_semeion')
METHODS = ('P','W','W0')
GAPS = (1,2,3)


def next_batches():
    coords = (build.HERE/'pendigits.xy').read_bytes()
    for name,raw in build.reproduce(coords).items():
        require((build.HERE/name).read_bytes()==raw,'earlier selection')
    prior = build.exclusions()
    batches, rows, _ = build.select(coords,prior)
    seen = {int(x,16) for batch in batches for x in batch}
    require(len(seen)==128 and rows[-1]==130,'prefix')
    blocked = set.union(*prior.values())
    selected, skipped = {}, []
    for i in range(rows[-1],build.COUNT):
        grid = build.raster(coords[i*16:(i+1)*16])
        if grid in blocked or grid in seen:
            skipped.append([i+1,'prior' if grid in blocked else 'duplicate'])
            continue
        selected[grid] = i+1
        seen.add(grid)
        if len(selected)==384:
            break
    require(len(selected)==384 and len(seen)==512 and not blocked & seen,'new grids')
    words = [f'{grid:016x}' for grid in selected]
    return dict(rows=list(selected.values()),skipped=skipped,
                grids=[words[k:k+32] for k in range(0,len(words),32)])


def prepare(base):
    with ZipFile(base/'traces.zip') as z:
        fw,_,_,_ = replay.firmware(z,sha(base/'freeze.json'))
    old = json.loads((base/'results.json').read_bytes())
    manifest = json.loads((base/'freeze.json').read_bytes())
    require(old['freeze']==sha(base/'freeze.json') and old['firmware']==digest(fw)
            and manifest['extra']==sha(study.EXTRA),'earlier study')
    for path,expected in manifest['files'].items():
        require(sha(path)==expected,'source '+path)
    selection = next_batches()
    scope = dict(earlier={f:sha(base/f) for f in ('traces.zip','results.json','freeze.json')},
                 sources={str(f):sha(f) for f in (HERE/'PLAN.md',HERE/'study.py',
                          study.HERE/'replay.py',Path('journal/inputs/build.py'),study.EXTRA)},
                 selection=digest(build.encode(selection)),coordinates=build.XY)
    sources = dict(freeze=digest(build.encode(scope)),boards=manifest['boards'],firmware=digest(fw))
    return fw,old,selection,scope,sources


def spacing(record):
    a,b = record['rounds'][0]['starts']
    require(a<b,'service interval')
    return b-a


def summary(measured):
    return dict(**measured,P_minus_W=measured['P']-measured['W'])


def process(base,launch):
    fw,old,selected,scope,sources = prepare(base)
    cases = {}
    suite = study.suite(study.EXTRA)
    for name in HISTORIES:
        original = old['cases'][name]
        case = cases[name] = {}
        for g in GAPS:
            keys = {'P':f's-{g}-1','W':f'w-{g}-{g}-1','W0':f'w-{g}-0-1'}
            rates = {m:spacing(original['runs'][k][1]) for m,k in keys.items()}
            require(all(rates[m]==original['slopes'][k] for m,k in keys.items()),'old rates')
            case[str(g)] = dict(original=summary(rates),batches=[])
        for i,batch in enumerate(selected['grids'],1):
            # One gap per launch. Only that gap's 32 inputs enter the image.
            inputs = study.example(dict(case=suite[name]['case'],service=[batch]*4))
            ref = study.reference(inputs)
            require(all(ref[k]==original[k] for k in ('scores','history')),'different search')
            for g in GAPS:
                values = {}
                for m in METHODS:
                    label = f'{name}-{i:02}-{g}-{m}'
                    h = g if m=='W' else 0
                    row = launch(label,sources,fw,inputs,ref,m=='P',g,h,1,2)
                    values[m] = spacing(row)
                case[str(g)]['batches'].append(summary(values))
            print(name,'batch',i,flush=True)
        for g,gap in case.items():
            gap['ranges'] = {}
            for k in gap['original']:
                samples = [row[k] for row in gap['batches']]
                gap['ranges'][k] = [min(samples),max(samples)]
            print(name,g,gap['ranges'],flush=True)
    return dict(scope=scope,freeze=sources['freeze'],selection=selected,cases=cases)


def run(root,base,wired_root,serial_root):
    def launch(label,sources,fw,inputs,ref,serial,g,h,span,n):
        board = sources['boards'][study.chip(serial,ref,h)]
        exe = (serial_root if serial else wired_root)/board['path']
        require(sha(exe)==board['sha256'],'simulator identity')
        if label.endswith('-1-P'):
            size = sum(f.stat().st_size for f in root.rglob('*') if f.is_file())
            require(size < 650*1024**2,'scratch reserve')
        meta = stage(root,label,lambda r:dict(record=study.simulate(
            r,exe,fw,inputs,ref,serial,g,h,span,n)),
            dict(scope=sources['freeze'],exe=board['sha256'],firmware=digest(fw),label=label))
        return meta['record']
    root.mkdir(parents=True,exist_ok=True)
    save(root/'results.json',process(base,launch))


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument('--run',type=Path)
    p.add_argument('--base',type=Path,default=study.HERE)
    p.add_argument('--wired-root',type=Path,default=Path('runs/edge-v1'))
    p.add_argument('--serial-root',type=Path,default=Path('runs/edge-complete'))
    a = p.parse_args()
    if a.run:
        run(a.run,a.base,a.wired_root,a.serial_root)
    else:
        from journal.diverse.replay import review
        review(HERE,a.base)


if __name__ == '__main__':
    main()
