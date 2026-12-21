"""Produce a compact, deterministic archive of measured runs, excluding host builds."""
import hashlib
from pathlib import Path
import zipfile

STUDIES = [('self-01','comparison-02','self-static'), ('self-size','comparison-size','self-static-size')]
ARCHIVE = Path('bootstrap/evidence.zip')


def export():
    roots = [x for study in STUDIES for x in study] + ['self-ties']
    with zipfile.ZipFile(ARCHIVE, 'x') as z:
        for root in roots:
            for p in sorted((Path('runs')/root).rglob('*')):
                if not p.is_file() or 'obj' in p.parts or p.name in ('net.json','complete.json'):
                    continue
                if p.suffix not in ('.json','.jsonl','.bin','.v','.c') and p.name not in (
                        'arm0.out','arm1.out','proof.out','fault.out','boot.out','state','checkpoint'):
                    continue
                data = p.read_bytes()
                if p.name.startswith('route'):
                    data = data.replace(str(Path.cwd()).encode(), b'<project>')
                if any(x in data for x in (b'/Users/', b'/private/', b'/var/folders/', b'ghp_')):
                    raise ValueError(p)
                z.writestr(zipfile.ZipInfo(str(p.relative_to('runs'))), data,
                           compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    digest = hashlib.sha256(ARCHIVE.read_bytes()).hexdigest()
    ARCHIVE.with_suffix('.sha256').write_text(f'{digest}  {ARCHIVE.name}\n')
    print(digest, ARCHIVE.stat().st_size)


if __name__ == '__main__':
    export()
