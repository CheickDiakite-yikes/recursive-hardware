"""Public evidence subset. Never distribute native executables or home directories."""
import hashlib,json,sys,zipfile
from pathlib import Path
from tools.record import sha,require

ROOT=Path('runs/shared')
ARCHIVE=Path('shared/evidence.zip')
FOLDERS=('s1','h1','closed','scale','xc','wstudy','engine','prune')
PILOTS=('pilot','opilot','wpilot','cc','layout','layout2')
RAW={'state','boot.out','arm0.out','arm1.out','trial.out','enumerate.out','compute.out',
     'small.out','proof.out','fault.out','synth.out','pnr7.err','pnr19.err','pnr41.err'}


def include(p):
    return ('obj' not in p.parts and p.name!='net.json' and
            (p.suffix in ('.json','.jsonl','.bin','.v') or p.name in RAW))


def clean(data):
    for s in [str(Path.cwd()),str(Path.cwd().resolve())]:
        data=data.replace(s.encode(),b'<project>')
    return data.replace(str(Path.home()).encode(),b"<home>")


def files(root,folders):
    for folder in folders:
        for p in sorted((root/folder).rglob('*')):
            if p.is_file() and include(p):
                yield str(p.relative_to(root)),p


def export():
    paths={}
    with zipfile.ZipFile(ARCHIVE,'x') as z:
        for name,p in files(ROOT,FOLDERS+PILOTS):
            data=p.read_bytes()
            if p.name not in ('state','image.bin') and p.suffix!='.bin':
                data=clean(data)
            require(not any(s in data for s in (b'/Users/',b'/private/',b'/var/folders/',b'ghp_',b'github_pat_')),name)
            paths[name]=hashlib.sha256(data).hexdigest()
            z.writestr(zipfile.ZipInfo(name),data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
        z.writestr(zipfile.ZipInfo('index.json'),json.dumps(paths,sort_keys=True).encode(),
                   compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    ARCHIVE.with_suffix('.sha256').write_text(sha(ARCHIVE)+'  evidence.zip\n')
    print(len(paths),ARCHIVE.stat().st_size)


if __name__=='__main__':export()
