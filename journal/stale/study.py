"""Complete the twelve matched batches with every intermediate wired prefix."""
from argparse import ArgumentParser
import json
from pathlib import Path

from journal.device import study
from journal.diverse import study as diverse
from journal.inputs.build import encode
from pulse.receipts import digest
from shared.stage import stage
from tools.record import require,save,sha

HERE = Path('journal/stale')


def process(base,earlier,launch):
    fw,old,selection,parent,sources = diverse.prepare(base)
    previous = json.loads((earlier/'results.json').read_bytes())
    require(previous['selection']==selection and previous['scope']==parent and
            previous['freeze']==sources['freeze'],'different batches or study')
    scope = dict(parent=sources['freeze'],results=sha(earlier/'results.json'),
                 traces=sha(earlier/'traces.zip'),plan=sha(HERE/'PLAN.md'),code=sha(HERE/'study.py'))
    sources['freeze'] = digest(encode(scope))
    cases = {}
    suite = study.suite(study.EXTRA)
    for name in diverse.HISTORIES:
        first = old['cases'][name]
        cases[name] = {}
        for g in (2,3):
            original = {}
            for h in range(1,g):
                key = f'w-{g}-{h}-1'
                original[f'W{h}'] = diverse.spacing(first['runs'][key][1])
                require(original[f'W{h}']==first['slopes'][key],'earlier spacing')
            cases[name][str(g)] = dict(original=original,batches=[])
        for i,batch in enumerate(selection['grids'],1):
            inputs = study.example(dict(case=suite[name]['case'],service=[batch]*4))
            ref = study.reference(inputs)
            require(all(ref[k]==first[k] for k in ('scores','history')),'different search')
            for g in (2,3):
                values = {}
                for h in range(1,g):
                    label = f'{name}-{i:02}-{g}-W{h}'
                    row = launch(label,sources,fw,inputs,ref,False,g,h,1,2)
                    values[f'W{h}'] = diverse.spacing(row)
                cases[name][str(g)]['batches'].append(values)
            print(name,'batch',i,flush=True)
        for g,gap in cases[name].items():
            gap['ranges'] = {}
            gap['minus_W'] = {}
            prior = previous['cases'][name][g]['batches']
            for k in gap['original']:
                values = [b[k] for b in gap['batches']]
                deltas = [v-b['W'] for v,b in zip(values,prior,strict=True)]
                gap['ranges'][k] = [min(values),max(values)]
                gap['minus_W'][k] = deltas
            print(name,g,gap['ranges'],gap['minus_W'],flush=True)
    return dict(scope=scope,freeze=sources['freeze'],cases=cases)


def run(root,base,earlier,wired):
    def launch(label,sources,fw,inputs,ref,serial,g,h,span,n):
        board = sources['boards'][study.chip(serial,ref,h)]
        exe = wired/board['path']
        require(sha(exe)==board['sha256'],'simulator identity')
        size = sum(f.stat().st_size for f in root.rglob('*') if f.is_file())
        require(size<220*1024**2,'scratch reserve')
        meta = stage(root,label,lambda r:dict(record=study.simulate(
            r,exe,fw,inputs,ref,serial,g,h,span,n)),
            dict(scope=sources['freeze'],exe=board['sha256'],firmware=digest(fw),label=label))
        return meta['record']
    root.mkdir(parents=True,exist_ok=True)
    save(root/'results.json',process(base,earlier,launch))


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument('--run',type=Path)
    p.add_argument('--base',type=Path,default=study.HERE)
    p.add_argument('--earlier',type=Path,default=diverse.HERE)
    p.add_argument('--wired-root',type=Path,default=Path('runs/edge-v1'))
    a = p.parse_args()
    if a.run:
        run(a.run,a.base,a.earlier,a.wired_root)
    else:
        from journal.stale.replay import review
        review(HERE,a.base,a.earlier)


if __name__=='__main__':
    main()
