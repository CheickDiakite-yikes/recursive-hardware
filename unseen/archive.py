"""Copy frozen workloads, retired operations, checkpoints and cost records for offline audit."""
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
import json
from shared.export import clean
from crossing.archive import encode,decode
from .inspect import digest
from tools.record import sha,require

ARCHIVE=Path('unseen/evidence.zip')
EARLIER=('dev','dev2','fast','hw','narrow','pilot','split','tree','vector')


def export(path=ARCHIVE,folders=EARLIER+('dev3','home','eval')):
    idx={}
    with ZipFile(path.with_suffix('.part'),'w') as z:
        def add(name,data):
            require(not any(t in data for t in (b'/Users/',b'/private/',b'/var/folders/',b'ghp_',b'github_pat_')),name)
            z.writestr(ZipInfo(name),data,compress_type=ZIP_DEFLATED)
        for key in folders:
            folder=Path('runs/unseen-'+key)
            require(folder.is_dir(),'missing stage')
            for sub in sorted(folder.iterdir()):
                if not sub.is_dir():continue
                group=key+'/'+sub.name
                buf=bytearray()
                for p in sorted(sub.rglob('*')):
                    if not p.is_file() or 'obj' in p.parts or p.name in ('net.json','guest.elf'):continue
                    checkpoint=p.name.startswith(('pre','next')) and not p.suffix
                    if p.suffix not in ('.bin','.out','.err','.json','.jsonl','.v','.cpp') and not checkpoint:continue
                    if key in EARLIER and sub.name!='core' and p.name not in ('events.jsonl','complete.json','task.json') and not p.name.startswith('run'):continue
                    name=group+'/'+str(p.relative_to(sub))
                    data=p.read_bytes()
                    if p.suffix!='.bin' and not checkpoint:data=clean(data)
                    if p.match('g*m*.bin'):
                        idx[name]=[digest(data),len(buf),len(data)]
                        buf.extend(data)
                    else:
                        idx[name]=digest(data)
                        add(name,data)
                if buf:add(group+'/transactions.xz',encode(buf))
        add('index.json',json.dumps(idx,sort_keys=True).encode())
    path.with_suffix('.part').replace(path)
    path.with_suffix('.sha256').write_text(sha(path)+'  '+path.name+'\n')
    print(len(idx),path.stat().st_size)


class Evidence:
    def __init__(self,path=ARCHIVE):
        require(sha(path)==path.with_suffix('.sha256').read_text().split()[0],'archive digest')
        self.z=ZipFile(path)
        self.idx=json.loads(self.z.read('index.json'))
        self.group=None

    def read(self,path):
        item=self.idx[path]
        if isinstance(item,list):
            group='/'.join(path.split('/')[:2])
            if self.group!=group:
                self.buf=decode(self.z.read(group+'/transactions.xz'))
                self.group=group
            expected,start,n=item
            data=self.buf[start:start+n]
        else:expected,data=item,self.z.read(path)
        require(digest(data)==expected,path)
        return data

    def json(self,path):
        return json.loads(self.read(path))


if __name__=='__main__':export()
