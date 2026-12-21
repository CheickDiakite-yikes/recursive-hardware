"""Check new execution against the released transaction and cycle tables."""
from pathlib import Path
import json,sys
from .archive import Evidence
from tools.record import require


def read(p):return json.loads(Path(p).read_text())


def compare(root,live=None,fast=None):
    pairs=read('crossing/forks.json')['pairs']
    for i,pair in enumerate(pairs):
        require(read(root/f'pair{i}/complete.json')['outcome']==pair,'fork differed')
    print(len(pairs),'matching paired forks')
    if live is None:return
    evidence=Evidence()
    reference=read('crossing/cycles.json')
    require(read(live/'train/complete.json')['stats']['cycles']==reference['training'],'training')
    count=0
    for row in reference['rows']:
        for name,key in [(live,'live'),(fast,'fast')]:
            for kind in ['bank','rom']:
                filename=f"{row['seed']}-{kind}/complete.json"
                new=read(name/filename)
                prior=evidence.json(key+'/'+filename)
                for arm,c in row[key].items():
                    if (arm=='rom')!=(kind=='rom'):continue
                    require(new[arm]==prior[arm] and new[arm]['cycles']==c,'service changed')
                    count+=1
    print(count,'matching service traces')


if __name__=='__main__':compare(*map(Path,sys.argv[1:]))
