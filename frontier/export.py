"""Reproduce the archival subset. Preserve source outputs and prune host-specific products."""
import zipfile
from pathlib import Path
from tools.record import sha,require

ROOT=Path('runs/frontier')
ARCHIVE=Path('frontier/evidence.zip')
FOLDERS=('exhaust','stress','hw02','witness01','proof01')


def export():
    with zipfile.ZipFile(ARCHIVE,'x') as z:
        for folder in FOLDERS:
            for p in sorted((ROOT/folder).rglob('*')):
                if not p.is_file() or 'obj' in p.parts or p.name in ('net.json','complete.json'):
                    continue
                if p.suffix not in ('.json','.jsonl','.v','.bin','.c') and p.name not in (
                        'state','cut.out','census.out','simulate.out','arm0.out','arm1.out',
                        'correct.out','mutant.out','proof.out','fault.out','boot.out'):
                    continue
                data=p.read_bytes()
                if p.name.startswith('route'):
                    data=data.replace(str(Path.cwd()).encode(),b'<project>')
                require(not any(s in data for s in (b'/Users/',b'/private/',b'/var/folders/',b'ghp_')),str(p))
                z.writestr(zipfile.ZipInfo(str(p.relative_to(ROOT))),data,
                           compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    ARCHIVE.with_suffix('.sha256').write_text(sha(ARCHIVE)+'  evidence.zip\n')


if __name__=='__main__':
    export()
