"""Check replay provenance, printed values and the offline demo against source data."""
import csv
from hashlib import sha256
import json
from pathlib import Path
import re
from .reprice import HERE, need
from .demo import render


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def audit():
    receipts = HERE/'receipts'
    for folder,prefix,log,expected in [
        ('rebuild','','events.jsonl',2),('rebuild','raw-','raw-events.jsonl',9),
        ('development','','attempts.jsonl',12)
    ]:
        entries = [json.loads(line) for line in (receipts/folder/log).read_text().splitlines()]
        need(len(entries)==expected,'stage count')
        for event in entries:
            stage=event.get('trial',event['stage'])
            need(digest(receipts/folder/(prefix+stage+'.out'))==event.get('redacted_stdout_sha',event['stdout_sha']),stage)
            if folder=='rebuild':
                need(event['exit']==0 and not event.get('timeout'),'failed command')
    names = ['examples.json','proof.jsonl.xz','blocks.zlib','summary.json',
             'optima.json','optima.zlib','edge.json','ties.json','ties.zlib']
    lines=(receipts/'rebuild/rebuild.out').read_text().splitlines()
    need(all(n+' identical' in lines for n in names),'missing clean regeneration')
    for name,d in json.loads((receipts/'hashes.json').read_bytes()).items():
        need(digest(HERE.parent/name)==d,name)
    old = json.loads((receipts/'manuscript/original.json').read_bytes())
    need(digest(receipts/'manuscript/0d7fab5.pdf')==old['output/pdf/eighth.pdf'],'first edition')
    examples=json.loads((HERE/'examples.json').read_bytes())
    r=examples[-1]
    need([p['peak'] for p in r['paths']]==[942,858,852] and r['end']==846,'lower')
    need(r['paths'][1]['closed']==dict(sizes={'8':1,'9':1155},states=1156,outside=280770),'cut')
    need((HERE/'eighth.html').read_text()==render(),'stale replay')
    with (HERE.parent/'paper/claims.csv').open(newline='') as f:
        rows=[r for r in csv.DictReader(f) if r['evidence'].startswith('eighth/')]
    need(len(rows)==11 and all((HERE.parent/c['evidence']).is_file() for c in rows),'claims')
    for p in HERE.glob('*.md'):
        for url in re.findall(r'\]\(([^)]+)\)',p.read_text()):
            if '://' not in url:
                need((p.parent/url.split('#')[0]).exists(),url)
    print('Verified nine rebuilt artifacts, development receipts, claims, proof links and replay.')


if __name__=='__main__':
    audit()
