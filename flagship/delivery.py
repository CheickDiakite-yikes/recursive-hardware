"""Draw an offline figure from recorded costs and produce reference browser cases."""
from itertools import product
import json
from pathlib import Path
import sys
from journal import returns
from tools.record import require

OUT = Path('flagship/delivery.html')
TEMPLATE = Path('flagship/delivery.html.in')


def panels():
    shifts = returns.model.changes()
    for label,changes in [('Original',dict.fromkeys(shifts,0)),('Longer',shifts)]:
        for key in returns.model.CASES:
            name = ('Optical' if key[0]=='A' else 'Semeion')+' '+key[1]+' · '+label
            yield name, returns.Panel(key,changes)


def fresh():
    from journal.windows.decision import samples
    for key,p,_ in samples(True):
        idn,workload=key.split('-')
        name=('Optical ' if key[0]=='A' else 'Semeion ')+idn[1]+' · Set '+workload
        yield name,p


def table_rows(series):
    tables = []
    for name,p in series:
        tables.append(dict(name=name, base=p.base, build=p.b,
                           rate={str(g)+k:v for (g,k),v in p.r.items()}))
    return tables


def render():
    data = json.dumps(dict(earlier=table_rows(panels()),new=table_rows(fresh()), fee=returns.FEE),separators=(',',':'),sort_keys=True)
    template = TEMPLATE.read_text()
    require(template.count('@DATA@')==1 and '<' not in data, 'template')
    return template.replace('@DATA@',data)


def reference():
    tables = [p for name,p in panels()]
    examples = []
    for x,y,z in [(50_000,200_000,0),(50_000,100_000,100_000),(0,0,0),
                  (24_561,100_000,0),(24_562,0,100_000),(129_806,500_000,500_000),
                  (129_807,500_000,500_000),(1_000_000,1_000_000,1_000_000),
                  (13_292,1_000_000,0),(13_293,1_000_000,0),(16908,11285,55072)]:
        for budget,h in product(range(3),[0,26_238,33_400,38_198,1_198_690_260,2_000_000_000]):
            examples.append([[x,y,z,budget,h],[p.race((x,y,z),budget,h)['margin_ns'] for p in tables]])
    return examples


def extra_checks():
    from journal.windows.pressure import switches
    jobs=[]
    for name,series in [('earlier',list(panels())),('new',list(fresh()))]:
        for q,k,h,rule in product([(50000,100000,100000),(50000,0,850000),(24561,100000,0)],
                                  range(3),[0,586443790,599331610],['temporary','every']):
            out=[]
            for label,p in series:
                costs={path:p.direct(path,q,k,h)+(h*switches(path) if rule=='every' else 0)
                       for path in p.base}
                wait,build=[min(v for path,v in costs.items() if path[1]==a) for a in 'P1']
                out.append(wait-build)
            jobs.append([name,rule,[*q,k,h],out])
    return jobs


if __name__=='__main__':
    if sys.argv[1:]==['--write']:
        OUT.write_text(render())
    elif sys.argv[1:]==['--cases']:
        print(json.dumps(reference()))
    elif sys.argv[1:]==['--extra']:
        print(json.dumps(extra_checks()))
    else:
        require(len(sys.argv)==1 and OUT.read_text()==render(),'delivery figure out of date')
        print('Offline delivery figure matches the 20 earlier and 120 new cost tables.')
