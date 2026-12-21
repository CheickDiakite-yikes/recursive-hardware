"""Public records for the two dynamic programs, choice check and guest forks."""
from pathlib import Path
import sys,json,zipfile
from tools.record import require,sha,save
from shared.export import clean
from .archive import digest,encode,decode
from .counts import compare
from .fork import TESTS,prepare,check
from .audit import events

ROOT=Path('crossing')
PATH=ROOT/'forks.zip'


def bundle():
    with zipfile.ZipFile(PATH,'x') as z:
        for name,key in [('fork','fork-final'),('count','odds'),('proof','final')]:
            root=Path('runs/cross-'+key)
            for p in sorted(root.rglob('*')):
                if not p.is_file() or p.name in ('search','independent','guest.elf'):continue
                filename=name+'/'+str(p.relative_to(root))
                data=p.read_bytes()
                if p.suffix!='.bin' and p.name!='state':data=clean(data)
                require(not any(t in data for t in (b'/Users/',b'/private/',b'/var/folders/',b'ghp_',b'github_pat_')),filename)
                if p.match('ops*.bin'):
                    data=encode(data)
                    filename+='.xz'
                z.writestr(zipfile.ZipInfo(filename),data,compress_type=zipfile.ZIP_DEFLATED)
    PATH.with_suffix('.sha256').write_text(sha(PATH)+'  forks.zip\n')


def audit():
    require(sha(PATH)==PATH.with_suffix('.sha256').read_text().split()[0],'receipt digest')
    rows=[]
    with zipfile.ZipFile(PATH) as z:
        costs,cycles,n=events(z.read('count/counts/try0/arm0.out'))
        require(n==0,'choice stage')
        compare(costs)
        binary=z.read('fork/build/try0/guest.bin')
        for i,case in enumerate(TESTS):
            base=f'fork/pair{i}/'
            info=json.loads(z.read(base+'complete.json'))
            require(all(sha(p)==v for p,v in info['sources'].items() if p.startswith(('crossing/','src/'))),'fork sources')
            folder=base+'try0/'
            image=z.read(folder+'image.bin')
            require(image==prepare(binary,case) and digest(z.read(folder+'state'))==info['files']['try0/state'],'inputs')
            arms=[]
            for mode in (0,1):
                e,_,count=events(z.read(folder+f'arm{mode}.out'))
                raw=decode(z.read(folder+f'ops{mode}.bin.xz'))
                require(len(raw)==count*28 and digest(raw)==info['files'][f'try0/ops{mode}.bin'],'records')
                arms.append((e,raw))
            out=check(case,image,arms)
            require(out==info['outcome'],'fork report')
            rows.append(out)
        return dict(firmware=len(binary),counts_cycles=cycles,pairs=rows)


if __name__=='__main__':
    export='--write' in sys.argv
    if export:bundle()
    data=audit()
    path=ROOT/'forks.json'
    if export:save(path,data)
    else:require(data==json.loads(path.read_text()),'receipt differs')
    for r in data['pairs']:
        print(r['probability'],r['distance'],r['prefix_ops'],r['prefix_sha'][:16])
