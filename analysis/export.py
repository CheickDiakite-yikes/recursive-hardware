"""Export an allowlisted portable subset. Unedited local raw data stay in runs/."""
import hashlib, json, re
from pathlib import Path

def include(p):
    parts=p.parts
    folder=parts[0]
    if folder=='start': return 'native' in parts or p.name in ('public.v','versions.txt')
    if folder=='miter01': return p.name!='sim'
    if folder=='smoke01':return p.name!='native'
    if folder in ('pilot01','adapt01','controls01','probe01','probe02','reclock01'):
        return ('obj' not in parts and p.name!='net.json' and p.name!='host'
                and p.suffix in ('.json','.jsonl','.out','.err','.v','.bin','.c','.sh') or p.name=='checkpoint')
    if folder in ('formal01','fault01'):
        return p.suffix in ('.jsonl','.out','.err','.vcd','.json','.sby') or p.name in ('wrong.v','extension.v')
    return False

def digest(b):return hashlib.sha256(b).hexdigest()
dest=Path('evidence')
dest.mkdir(exist_ok=False)
entries={}
for p in sorted(Path('runs').rglob('*')):
    rel=p.relative_to('runs')
    if not p.is_file() or not include(rel):continue
    raw=p.read_bytes()
    data=raw
    if p.name!='checkpoint' and p.suffix!='.bin':
        s=raw.decode().replace(str(Path.cwd()),'<project>').replace(str(Path.home()),'<home>')
        s=re.sub(r'(/private)?/var/folders/[^\s"]+', '<temporary>',s)
        data=s.encode()
    if re.search(rb'/Users/|private key|gh[pousr]_|https://[^/ ]+@|/var/folders/|MacBook-Pro\.local',data,re.I): raise ValueError(str(p))
    entry=dict(sha256=digest(data))
    if data!=raw:entry['local_sha256']=digest(raw)
    q=dest/rel;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(data)
    entries[str(rel)]=entry
(dest/'hashes.json').write_text(json.dumps(entries,sort_keys=True,indent=1)+'\n')
print(len(entries),'files,',sum('local_sha256' in e for e in entries.values()),'with normalized paths')
