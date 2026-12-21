"""Lossless public trace bundle. Transpose bytes of 28-byte records before compression."""
from pathlib import Path
import hashlib,json,lzma,zipfile,sys
from tools.record import sha,require
from shared.export import clean

ARCHIVE=Path('crossing/evidence.zip')
FOLDERS=('pre','core','hw','fit','pilot','live','fastdev','fast')


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def encode(raw):
    require(len(raw)%28==0,'partial op')
    return lzma.compress(b''.join(raw[j::28] for j in range(28)),preset=1)


def decode(payload):
    data=lzma.decompress(payload,memlimit=64*1024**2)
    size=len(data)//28
    require(len(data)==size*28,'partial column')
    raw=bytearray(len(data))
    for j in range(28):raw[j::28]=data[j*size:(j+1)*size]
    return bytes(raw)


def export():
    entries={}
    with zipfile.ZipFile(ARCHIVE,'x') as z:
        for key in FOLDERS:
            folder=Path('runs/cross-'+key)
            require(folder.is_dir(),'missing stage')
            for p in sorted(folder.rglob('*')):
                if not p.is_file() or 'obj' in p.parts or p.name in ('net.json','guest.elf','compile.out'):continue
                if p.suffix not in ('.py','.v','.bin','.json','.jsonl','.out','.err','.S','.h') and p.name!='state':continue
                name=f'{key}/{p.relative_to(folder)}'
                data=p.read_bytes()
                if p.suffix!='.bin' and p.name!='state':data=clean(data)
                require(not any(t in data for t in (b'/Users/',b'/private/',b'/var/folders/',b'ghp_',b'github_pat_')),name)
                entries[name]=digest(data)
                if p.match('ops*.bin'):
                    data=encode(data)
                    name+='.xz'
                z.writestr(zipfile.ZipInfo(name),data,compress_type=zipfile.ZIP_DEFLATED)
        z.writestr(zipfile.ZipInfo('index.json'),json.dumps(entries,sort_keys=True).encode(),
                   compress_type=zipfile.ZIP_DEFLATED)
    ARCHIVE.with_suffix('.sha256').write_text(sha(ARCHIVE)+'  evidence.zip\n')
    print(len(entries),ARCHIVE.stat().st_size)


class Evidence:
    def __init__(self):
        require(sha(ARCHIVE)==ARCHIVE.with_suffix('.sha256').read_text().split()[0],'archive digest')
        self.z=zipfile.ZipFile(ARCHIVE)
        self.idx=json.loads(self.z.read('index.json'))

    def read(self,path):
        data=decode(self.z.read(path+'.xz')) if Path(path).match('ops*.bin') else self.z.read(path)
        require(digest(data)==self.idx[path],path)
        return data

    def json(self,path):
        return json.loads(self.read(path))


if __name__=='__main__':export()
