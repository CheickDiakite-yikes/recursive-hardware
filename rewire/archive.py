"""Raw event archive and bitstream round-trip. No native executables."""
import json,sys,tempfile,subprocess
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
from shared.export import clean
from tools.record import require,sha
from .study import BASE
from .model import digest

BUNDLE=BASE/'evidence.zip'


def write(root):
    index={}
    with ZipFile(BUNDLE.with_suffix('.tmp'),'w') as z:
        for p in sorted(root.rglob('*')):
            if not p.is_file() or 'obj' in p.parts or p.name=='guest.elf' or p.suffix in ('.config','.smt2'):continue
            key=str(p.relative_to(root))
            data=p.read_bytes()
            if p.suffix not in ('.bit','.bin') and p.name!='saved':data=clean(data)
            require(not any(t in data for t in (b'/Users/',b'/private/',b'/var/folders/',b'ghp_',b'github_pat_')),key)
            index[key]=digest(data)
            z.writestr(ZipInfo(key),data,compress_type=ZIP_DEFLATED,compresslevel=5)
        z.writestr('index.json',json.dumps(index,sort_keys=True))
    BUNDLE.with_suffix('.tmp').replace(BUNDLE)
    BUNDLE.with_suffix('.sha256').write_text(sha(BUNDLE)+'  evidence.zip\n')
    print(len(index),'entries',BUNDLE.stat().st_size,'bytes')


class Archive:
    def __init__(self):
        require(sha(BUNDLE)==BUNDLE.with_suffix('.sha256').read_text().split()[0],'archive checksum')
        self.zip=ZipFile(BUNDLE)
        self.index=json.loads(self.zip.read('index.json'))

    def read(self,key):
        data=self.zip.read(key)
        require(digest(data)==self.index[key],key)
        return data

    def json(self,key):return json.loads(self.read(key))


def roundtrip():
    a=Archive()
    out={}
    with tempfile.TemporaryDirectory() as d:
        first=Path(d)/'first.bit'
        config=Path(d)/'test.config'
        again=Path(d)/'again.bit'
        for key in sorted(a.index):
            if not key.endswith('.bit'):continue
            first.write_bytes(a.read(key))
            for cmd in [['ecpunpack',first,config],['ecppack','--compress',config,again]]:
                subprocess.run(cmd,timeout=20,check=True,capture_output=True)
            require(again.read_bytes()==first.read_bytes(),'round trip')
            out[key]=sha(again)
            print(key,flush=True)
    require(len(set(out.values()))==len(out),'duplicate bitstream')
    text=json.dumps(out,indent=2,sort_keys=True)+'\n'
    dest=BASE/'roundtrip.json'
    if '--write' in sys.argv:dest.write_text(text)
    else:require(text==dest.read_text(),'round trips')


if __name__=='__main__':
    if sys.argv[1]=='roundtrip':roundtrip()
    else:write(Path(sys.argv[1]))
