"""Collect checked evidence without copying host executables, caches or local paths."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from tools.record import require, sha


def digest(data):
    return sha256(data).hexdigest()


def include(filename, dedicated):
    return (filename in {'events.jsonl', 'state', 'guest.bin', 'image.bin', 'sim.out',
                         'native.bin', 'native-time.out', 'vectors.out', 'rows.hex',
                         'proof.out', 'mutant.out', 'traffic.out', 'traffic.hex',
                         'witness.json', 'pins.lpf'} or
            (filename == 'net.json' and dedicated) or
            filename.endswith(('.v', '.bit')) or
            filename.startswith('route') and filename.endswith('.json'))


def write(archive, name, data):
    require(b'/Users/' not in data and b'/private/var/' not in data and b'/home/' not in data,
            'private path in '+name)
    info = ZipInfo(name)
    info.external_attr = 0o644 << 16
    archive.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=8)


def collect(root, dedicated, dest):
    """Keep original hashes even for omitted files and path-normalized text."""
    paths = [str(Path.cwd()).encode(), str(Path('.local').resolve().parent).encode()]
    groups = set()
    require(not dest.exists(),'use a new filename')
    temp = dest.with_suffix('.partial')
    with ZipFile(temp,'x') as z:
        for folder in (root,dedicated):
            for record in sorted(folder.glob('*/complete.json')):
                name = record.parent.name
                require(name not in groups,'duplicate stage')
                groups.add(name)
                meta = json.loads(record.read_bytes())
                attempt = meta['attempt']
                require(attempt.startswith('try') and attempt[3:].isdigit(),'invalid attempt')
                base = record.parent/attempt
                actual = {str(p.relative_to(record.parent)):sha(p) for p in base.rglob('*')
                          if p.is_file() and ('obj' not in p.parts or p.name=='Vsystem')}
                require(meta['files']==actual, 'raw evidence changed in '+name)
                index, changed = {}, []
                for key in sorted(actual):
                    path = record.parent/key
                    if not include(path.name, folder==dedicated):
                        continue
                    data = path.read_bytes()
                    if path.suffix in ('.json','.jsonl','.v','.out'):
                        for prefix in paths:
                            data = data.replace(prefix + b'/', b'./')
                    if digest(data)!=actual[key]:
                        changed.append(path.name)
                    index[path.name] = digest(data)
                    write(z,name+'/'+path.name,data)
                meta.update(included=index,normalized=changed)
                write(z,name+'/complete.json',(json.dumps(meta,sort_keys=True,indent=2)+'\n').encode())
    temp.rename(dest)


def main():
    parser = ArgumentParser(description=__doc__)
    for arg in ('root','dedicated','output'):
        parser.add_argument(arg,type=Path)
    a = parser.parse_args()
    collect(a.root,a.dedicated,a.output)
    print(sha(a.output),a.output,a.output.stat().st_size,'bytes')


if __name__ == '__main__':
    main()
