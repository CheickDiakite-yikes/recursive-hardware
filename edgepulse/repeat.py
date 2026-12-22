"""Compare independently generated builds. Keep host costs separate."""
import json
from pathlib import Path
from zipfile import ZipFile
from collections import Counter
import sys
from .audit import ROOT, RESULTS, require, sha, digest
from tools.record import save


def compare(first,second):
    # First output directory has the primary, paired and split runs.
    # The later serial core was an additional experiment.
    paths = dict(evidence=first/'edge-out/evidence.zip',race=first/'race/race.zip',
                 paired=first/'paired.zip',serial=second/'serial/serial.zip')
    counts = Counter()
    checks = {}
    for name,new in paths.items():
        old = ROOT/(name+'.zip')
        with ZipFile(old) as a, ZipFile(new) as b:
            require(set(a.namelist())==set(b.namelist()),'bundle coverage')
            matched = {}
            for p in sorted(a.namelist()):
                f = p.split('/')[-1]
                if f=='state' or f.endswith('.state'):
                    typ = 'checkpoints'
                elif f.endswith('.bit'):
                    typ = 'bitstreams'
                elif f=='sim.out' or (name=='race' and f.endswith('.out')):
                    typ = 'transcripts'
                elif f=='guest.bin':
                    typ = 'firmware'
                elif f=='extension.v':
                    typ = 'extensions'
                else:
                    continue
                require(a.read(p)==b.read(p),'reproduction disagreement '+name+'/'+p)
                matched[p] = digest(a.read(p))
                counts[typ] += 1
            checks[name] = dict(original=sha(old),repeat=sha(new),agreed=matched)
    original = json.loads(RESULTS.read_bytes())
    rerun = json.loads((first/'edge-out/results.json').read_bytes())
    costs = {}
    for case,d in original['data'].items():
        other = rerun['data'][case]
        for f in ['history','stages','quality','gates','fastest_fixed']:
            require(d.get(f)==other.get(f),'scientific result changed')
        costs[case] = dict(original=d['rebuilt']['after_start_s'],
                           repeat=other['rebuilt']['after_start_s'])
    return dict(counts=dict(counts),verified=checks,rebuilt_s=costs,repeat_jobs=rerun['workload'])


def check():
    out = json.loads((ROOT/'repeat.json').read_bytes())
    require(set(out['verified'])=={'evidence','race','paired','serial'},'repeat scope')
    counts = Counter()
    for name,v in out['verified'].items():
        p = ROOT/(name+'.zip')
        require(v['original']==sha(p),'comparison on another archive')
        with ZipFile(p) as a:
            require(all(digest(a.read(key))==h for key,h in v['agreed'].items()),'original changed')
            for key in v['agreed']:
                k = key.split('/')[-1]
                if k=='state' or k.endswith('.state'):
                    counts['checkpoints']+=1
                elif k=='guest.bin':
                    counts['firmware']+=1
                elif k.endswith('.bit'):
                    counts['bitstreams']+=1
                elif k=='extension.v':
                    counts['extensions']+=1
                elif k=='sim.out' or (name=='race' and k.endswith('.out')):
                    counts['transcripts']+=1
                else:
                    raise ValueError('unexpected repeat member')
    require(counts==out['counts']==dict(checkpoints=99,firmware=9,bitstreams=48,
                                       transcripts=99,extensions=16),'repeat totals')
    return out


if __name__=='__main__':
    if len(sys.argv)>1:
        first,second,dest = map(Path,sys.argv[1:])
        out = compare(first,second)
        save(dest,out)
    else:
        out = check()
    print(out['counts'],out['rebuilt_s'])
