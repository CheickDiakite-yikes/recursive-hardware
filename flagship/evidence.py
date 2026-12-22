"""Build an offline record of the values used in the synthesis. Python 3.10+."""
import csv
import json
from pathlib import Path
import subprocess
import sys
from tools.record import require, save, sha
from . import circuits, moves, schedules, search, service

ROOT = Path('flagship')
PATH = ROOT/'evidence.json'
REPORTS = ('main','ring','drift','self','frontier','shared','clocks','six',
           'pulse','pulse-ii','one-slot','seven','eighth','sixteen')


def source_pages():
    original = {}
    for name in REPORTS:
        path = f'output/pdf/{name}.pdf'
        raw = subprocess.check_output(['pdftotext',path,'-'],timeout=20)
        pages = [p for p in raw.split(b'\f') if p.strip()]
        require(all(len(p.strip())>70 for p in pages),path)
        original[name] = dict(file=path,pages=len(pages),sha=sha(path))
    require(sum(s['pages'] for s in original.values())==117,'report coverage')
    return original


def contrasts(s):
    rows = s['ring']['pairs']
    good = [r for r in rows if r['eligible']]
    require(len(good)==91 and all(r['bank'] < r['on'] < r['off'] for r in good),
            'per-pair ranking')
    cutoffs = sorted({r[mode] for r in good for mode in ('bank','on','off')} | {500000,0})
    curve = [[t]+[sum(r[m] <= t for r in good) for m in ('bank','on','off')] for t in cutoffs]
    peak = max(on-off for t,bank,on,off in curve)
    require(peak == 52 and curve[-1][0] == 955767,'threshold result changed')
    with open('ring/tables/routes.csv') as f:
        routes = list(csv.DictReader(f))
    area = {}
    for name in ('empty','216','104-216','all'):
        runs = [r for r in routes if r['core']==name]
        require(len(runs)==3 and all(r['fits']=='True' for r in runs),'ring routes')
        area[name] = dict(cells=max(int(r['cells']) for r in runs),
                          ff=max(int(r['ff']) for r in runs),
                          mhz=min(float(r['mhz']) for r in runs))
    return dict(curve=curve,peak=peak,area=area)


def assemble():
    src = source_pages()
    s = search.collect()
    c = circuits.collect()
    m = moves.collect()
    plans = schedules.collect()
    require(plans == json.loads(schedules.PATH.read_bytes()),'changed schedule evidence')
    stress = service.collect()
    require(stress == json.loads(service.PATH.read_bytes()),'changed workload comparison')
    for k,study in plans['cases'].items():
        # Defense against conflating the original two programs, now distinct controls.
        require(study['continuous']['ticks_saved']==34164 and
                study['continuous']['earlier']==117,'continuous sensitivity')
        cost = c['edgepulse'][k]['cost']
        require(cost['repeated_s'] == study['routes'][0]['totals_s']['123']
                and max(study['cells'])<=2300, 'seed 7 or cell sensitivity')
        for route in study['routes']:
            require(min(route['totals_s'],key=route['totals_s'].get)=='none' and
                    all(not v['earlier'] for v in route['arrival'].values()),'arrival counterexample')
            cold = route['versus_programmable_cold']
            require((cold['repeated_first'],cold['once_first'])==(41,117),'cold order changed')
    all_sources = set(c.pop('sources'))|set(plans['sources'])|{str(schedules.PATH)}
    all_sources.update(stress['hashes'])
    all_sources.add(str(service.PATH))
    for study in s.values():
        all_sources.update(study['paths'])
    for group in m.pop('sources').values():
        all_sources.update(group)
    all_sources.update(['ring/tables/routes.csv','unseen/twins.json','edgepulse/lock.json',
                        'edgepulse/repeat.json','edgepulse/comparison.json','pulse/data/README.md',
                        'pulse/data/SEMEION.md','edgepulse/PROTOCOL.md','crossing/README.md'])
    comp = json.loads(Path('edgepulse/comparison.json').read_bytes())
    board = comp['serial_board']
    programmable = max(v['TRELLIS_COMB'] for v in board)
    require(programmable==2303, 'cap exception')
    twin = json.loads(Path('unseen/twins.json').read_bytes())['witness']
    require(twin['scalar']==twin['right'] and len(twin['right'])==8,'twin witness')
    return dict(reports=src,search=s,circuits=c,moves=m,supplement=contrasts(s),
                programmable_cells=programmable,clock_example=twin,
                hashes={p:sha(p) for p in sorted(all_sources)})


def read():
    data = json.loads(PATH.read_bytes())
    for p,h in data['hashes'].items():
        require(sha(p)==h,'changed evidence '+p)
    for ref in data['reports'].values():
        require(sha(ref['file'])==ref['sha'],'source paper changed')
    return data


if __name__=='__main__':
    data = assemble()
    if sys.argv[1:]==['--write']:
        save(PATH,data)
    require(sys.argv[1:] in ([],['--write']) and data==read(),'evidence drift')
    print(len(data['reports']), 'reports and', len(data['hashes']), 'input files checked')
