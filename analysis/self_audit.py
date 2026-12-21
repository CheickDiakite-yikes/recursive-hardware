"""Recompute the tables from raw events, transaction files and placement reports."""
import hashlib
import json
import sys
import zipfile
from itertools import combinations
from pathlib import Path
from .self_archive import ARCHIVE, STUDIES
from .self_controls import flat, reuse, advance
from .self_static import source
from bootstrap.experiment import parse, fit, require, sha
from bootstrap.units import rtl, contract
from bootstrap.isa import BASES, oracle, image, unit, rewrite, winner, read_guest


def digest(data):
    return hashlib.sha256(data).hexdigest()


class Evidence:
    def __init__(self):
        require(sha(ARCHIVE) == ARCHIVE.with_suffix('.sha256').read_text().split()[0], 'archive')
        self.z = zipfile.ZipFile(ARCHIVE)
        require(self.z.testzip() is None, 'corrupt member')
        self.forks = 0
        self.cores = 0

    def data(self, name):
        return json.loads(self.z.read(name))

    def core(self, path, record):
        units = record['units']
        require(self.z.read(path+'/extension.v').decode() == rtl(units), 'rtl')
        require(self.z.read(path+'/spec.v').decode() == contract(units), 'spec')
        require(b'SUCCESS!' in self.z.read(path+'/proof.out'), 'proof')
        if units:
            require(b'FAIL!' in self.z.read(path+'/fault.out'), 'fault')
            require(self.z.read(path+'/fault.v').decode() == rtl(units, True), 'mutation')
            require(self.data(path+'/witness.json')['signal'], 'witness')
        rows = record['routes']
        require([row['seed'] for row in rows] == [7,19,41], 'missing seed')
        for row in rows:
            rep = self.data(f"{path}/route{row['seed']}.json")
            clock, = rep['fmax'].values()
            require(clock['achieved'] == row['mhz'] and clock['constraint']==25, 'clock')
            require(all(row[k] == v['used'] for k,v in rep['utilization'].items()), 'area')
        require(record['fits'] == fit(rows), 'gate')
        self.cores += 1

    def fork(self, name, paths, code, counts, units):
        d = self.data(name+'/fork.json')
        require(self.z.read(name+'/image.bin') == image(paths, code, counts), 'RAM')
        require(d['image'] == digest(self.z.read(name+'/image.bin')), 'image')
        require(d['checkpoint'] == digest(self.z.read(name+'/state')), 'checkpoint')
        candidates = oracle(code, counts, len(units))
        require(candidates == d['candidates'], 'candidate list')
        for i,path in enumerate(paths):
            log = self.z.read(f'{name}/arm{i}.out').decode()
            ops = self.z.read(f'{name}/ops{i}.bin')
            a = parse(log, ops, BASES[i], path, units, candidates)
            require(a == d['arms'][str(i)], 'raw trace')
        self.forks += 1
        return d

    def static(self, name, base, counts, solution, profile, ordinary):
        d = self.data(name+'/static.json')
        require(self.z.read(name+'/static.c').decode() == source(), 'static source')
        program = read_guest(self.z.read(name+'/static.bin'))
        require(self.z.read(name+'/image.bin') == image([base,program],base,counts), 'static image')
        require(d['checkpoint'] == digest(self.z.read(name+'/checkpoint')), 'static checkpoint')
        proposals = [(k,x) for row in oracle(base,counts,0) for k,x in zip((3,4),row)]
        for i in (0,1):
            log = self.z.read(f'{name}/arm{i}.out').decode().splitlines()
            events = [list(map(int,l.split()[1:])) for l in log if l.startswith('E ')]
            end = list(zip((3,4,7),solution)) if i else [(7,solution[0])]
            require([(e,v) for e,v,*_ in events] == [(2,0)]+proposals+end, 'static outputs')
            m, = [list(map(int,l.split()[1:])) for l in log if l.startswith('M ')]
            require(m[4:6] == [0,0] and m[0] == m[2]-m[1] == events[-1][2], 'static timing')
            require(m[0] == (d['selection'] if i else ordinary), 'static cycles')
        require(d['sites']==solution and profile+d['selection']==d['total'], 'one-shot')
        self.forks += 1
        return d

    def study(self, name, other, fixed):
        stages = self.data(name+'/done.json')['stages']
        require(len(stages)==4, 'early termination')
        for path,h in stages[0]['config']['inputs'].items():
            require(sha(path)==h, 'source drift '+path)
        base = read_guest(self.z.read(name+'/g0/try0/guest.bin'))
        require(base == read_guest(self.z.read(other+'/shadow/guest.bin')), 'virtual source')
        require(self.z.read(other+'/shadow/extension.v').decode() == rtl([]), 'virtual hardware')
        counts0 = stages[0]['counts']
        require(oracle(base,counts0,0,7)==oracle(base,counts0,0), 'new longer chains')
        code = base
        mapping = list(range(len(code)))
        units, table = [], []
        for g,a in enumerate(stages):
            p = f"{name}/g{g}/{a['attempt']}"
            require(a['code']==code and a['units']==units and a['fits'], 'lineage')
            self.core(p, a)
            ones = [1]*len(code)
            profile = self.fork(p+'/profile',[code,code],code,ones,units)['arms']
            require(profile['0']==profile['1'], 'sham')
            counts = profile['0']['profile']
            require(counts==a['counts'], 'profile')
            search = self.fork(p+'/search',[base,code],code,counts,units)
            require(search==a['search'], 'search')
            slow,fast = [search['arms'][i] for i in ('0','1')]
            require(not any(slow['hits']) and all(fast['hits']), 'hardware use')
            v = other+'/shadow/'
            blank = [None]*g
            prof0 = self.fork(v+f'p{g}',[base,base],code,ones,blank)['arms']['0']
            projected = [prof0['profile'][j] for j in mapping]
            require(projected==counts, 'virtual profile')
            guest = self.fork(v+f's{g}',[base,base],code,projected,blank)
            require(guest['arms']['0']==slow and guest['candidates']==search['candidates'], 'virtual selection')
            marginal = slow
            reused = fast
            if g >= 2:
                m = self.fork(p+'/marginal',[stages[g-1]['code'],code],code,counts,units)
                require(m['arms']['1']==fast and m['arms']['0']['hits'][-1]==0, 'marginal')
                marginal = m['arms']['0']
            if g:
                best = flat(base, counts0, g)
                require(best['code']==code and [u['expr'] for u in units]==
                        [u['expr'] for u in best['units']], 'flat mapping')
                mapped,_ = reuse(base,best['units'])
                f = self.fork(other+f'/reuse{g}',[code,mapped],code,counts,units)
                require(f['arms']['0']==fast,'changed work')
                reused = f['arms']['1']
            table.append(dict(g=g, candidates=len(search['candidates']), software=slow['cycles'],
                enabled=fast['cycles'], hits=sum(fast['hits']), previous=marginal['cycles'],
                reuse=reused['cycles'], profile=profile['1']['cycles'], virtual_profile=prof0['cycles'],
                cells=a['routes'][0]['TRELLIS_COMB'], min_mhz=min(x['mhz'] for x in a['routes'])))
            choice = winner(guest['candidates'])
            require(unit(code,choice)==a['choice'], 'guest choice')
            if g < 3:
                units.append(unit(code,choice))
                code = rewrite(code,[choice],g)
                mapping = advance(mapping,choice)
        static = self.static(fixed,base,counts0,best['sites'],table[0]['profile'],table[0]['software'])
        costs = dict(staged=sum(t['profile']+t['enabled'] for t in table[:3]),
                     virtual=sum(t['virtual_profile']+t['software'] for t in table[:3]),
                     fixed=static['total'])
        return dict(table=table,costs=costs)

    def census(self):
        s = self.data('self-01/done.json')['stages']
        base = s[0]['code']
        scores = oracle(base,s[0]['counts'],0)
        best = flat(base,s[0]['counts'],3)
        tied = [k for k,v in scores if 3*v==best['score']]
        require(len(tied)==6 and best['ties']==20 and best['total']==816, 'tie count')
        rows = []
        raw = self.data('self-ties/census.json')
        for item,group in zip(raw,combinations(range(6),3),strict=True):
            key = ''.join(map(str,group))
            p = f"self-ties/{key}/{item['attempt']}"
            units = [unit(base,tied[i]) for i in group]
            require(item['key']==key and item['units']==units, 'wrong set')
            self.core(p,item)
            routes = item['routes']
            row = dict(key=key, cells=routes[0]['TRELLIS_COMB'],
                       mhz=min(v['mhz'] for v in routes), fits=item['fits'], first=None,last=None)
            if item['fits']:
                mapped,_ = reuse(base,units)
                for index,name in ((0,'first'),(3,'last')):
                    target = s[index]
                    f = self.fork(p+f'/test{index}',[base,mapped],target['code'],target['counts'],units)
                    require(f['arms']['0']['cycles']==target['search']['arms']['0']['cycles'], 'baseline')
                    require(all(f['arms']['1']['hits']), 'dead')
                    row[name] = f['arms']['1']['cycles']
            else:
                require(not item['task'], 'failed fit counted')
            rows.append(row)
        return rows

    def ledger(self):
        result = {}
        for f in self.z.namelist():
            if not f.endswith('events.jsonl'):
                continue
            for line in self.z.read(f).splitlines():
                row = json.loads(line)
                require(row['exit']==0 and not row.get('timeout'), 'failed job')
                stage = row['stage']
                stdout = f.removesuffix('events.jsonl')+stage+'.out'
                if stdout in self.z.namelist():
                    require(digest(self.z.read(stdout))==row['stdout_sha'],'stage output')
                if stage.startswith('pnr'):
                    stage = 'routing'
                p = f.split('/')[0]
                if p.startswith('self-0') or p=='self-size':
                    p += '/'+f.split('/')[1]
                bucket = result.setdefault(p,{}).setdefault(stage,dict(n=0,seconds=0,peak=0))
                bucket['n'] += 1
                bucket['seconds'] += row['wall_s']
                bucket['peak'] = max(bucket['peak'],row['peak_rss_bytes'])
        return result


def audit():
    e = Evidence()
    studies = [e.study(*paths) for paths in STUDIES]
    ties = e.census()
    result = dict(studies=studies,ties=ties,ledger=e.ledger(),forks=e.forks,cores=e.cores)
    e.z.close()
    return result


if __name__ == '__main__':
    report = audit()
    p = Path('bootstrap/results.json')
    if '--write' in sys.argv:
        p.write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
    require(json.loads(p.read_text())==report,'different results')
    for s in report['studies']:
        print(s['costs'])
    print(report['forks'],'forks,',report['cores'],'routed configurations including repeats,',
          sum(x['fits'] for x in report['ties']), 'of 20 tied triples fit')
