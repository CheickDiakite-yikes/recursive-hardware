"""Replay every search with real time-sharing and check operation digests."""
import sys,json,struct,zipfile
from pathlib import Path
from ring.results.archive import Archive,sha_bytes,name,payload,require
from ring.folded.build import Run,sha,load,save,WIDTHS
from ring.results.export import put

def evaluate(q,a,row,w,exe):
    seed=row['seed'];j=row['stage']
    d=f'p{seed}/g{j}/search/'
    base=d+'bank/'
    old=a.get(base+'full.json')
    init=a.get(base+'initial.json')
    code=a.raw('firmware/'+name(row['prefix'],True)+'/guest.bin')
    image=(code.ljust(0x6800,b'\0')+payload(a.raw(d+'truth.bin'),init['depth'])).ljust(32768,b'\0')
    require(sha_bytes(image)==init['image'],'firmware mismatch')
    ram=q.d/'image.bin';snap=q.d/'state'
    ram.write_bytes(image)
    q.call('boot',exe,snap,-1,0,ram,0)
    ops=q.d/'full.ops'
    L=32//w-1
    log=q.call('full',exe,snap,3,50000000,ops,L)
    raw=ops.read_bytes()
    require(len(raw)==28*old['custom'],'transaction count')
    original=bytearray(raw)
    n=0
    for n,(issue,end,*_) in enumerate(struct.iter_unpack('<7I',raw),1):
        struct.pack_into('<II',original,28*(n-1),issue-n*L,end-n*L)
    require(sha_bytes(original)==old['ops_sha'],'transaction sequence or simulated times')
    parts=log.splitlines()
    e=[list(map(int,x.split()[1:])) for x in parts[:-2]]
    gold,metrics=a.trace(base+'full')
    require(len(e)==len(gold)==258,'event count')
    for v,g in zip(e,gold):
        require(v[:2]+v[3:]==g[:2]+g[3:] and v[2]==g[2]+L*g[4],'disagreement')
    g=parts[-2].split();m=list(map(int,parts[-1].split()[1:]))
    require(g[0]=='G' and m[-1]==int(g[-1])==n*L and m[3:9]==metrics[3:9] and m[0]==e[-1][2],'retirements')
    return dict(seed=seed,stage=j,width=w,delay=L,cycles=m[0],ops=n,waits=m[-1],bank=row['bank'],
            staged=row['cycles_on'],software=row['software'],error=m[0]-row['bank']-n*L,
            base_digest=old['ops_sha'],delayed_digest=sha_bytes(raw))

def run(path,root):
    a=Archive(path)
    root=Path(root)
    ver=dict(archive=sha(path),script=sha('ring/folded/run.py'),hardware=sha(root/'sources.json'))
    stamp=root/'replay.json'
    if stamp.exists():require(load(stamp)==ver,'source change')
    else:save(stamp,ver)
    allrows=[]
    for w in WIDTHS:
        base=root/f'w{w}'
        c=load(base/'build.json')
        require(sha(c['exe'])==c['exe_sha'],'exe')
        rows=[]
        for r in a.rows:
            folder=base/f"p{r['seed']}-g{r['stage']}"
            receipt=folder/'done.json'
            if not receipt.exists():
                q=Run(folder/('a%d'%len(list(folder.glob('a*')))))
                obs=evaluate(q,a,r,w,c['exe'])
                save(receipt,dict(attempt=q.d.name,obs=obs,files={p.name:sha(p) for p in q.d.iterdir()}))
            doc=load(receipt)
            for p,h in doc['files'].items():require(sha(folder/doc['attempt']/p)==h,'raw record')
            rows.append(doc['obs'])
        allrows.extend(rows)
        print('Width',w,'verified searches',len(rows),'cycles',sum(r['cycles'] for r in rows),flush=True)
    save(root/'results.json',allrows)

def pack(root,out):
    root=Path(root)
    with zipfile.ZipFile(out,'x') as z:
        for n in ('replay.json','sources.json','results.json'):put(z,n,(root/n).read_bytes())
        for w in WIDTHS:
            h=root/f'w{w}'
            x=load(h/'build.json')
            prefix=h.name+'/'
            put(z,prefix+'build.json',(h/'build.json').read_bytes())
            d=Path(x['exe']).parent.parent
            for filename in ('system.v','extension.v','events.jsonl','proof.v','check.sby','bmc.out',
                             'route7.json','route19.json','route41.json'):
                b=(d/filename).read_bytes().replace(str(Path.cwd()).encode()+b'/',b'./')
                put(z,prefix+filename,b)
            for folder in sorted(h.glob('p*-g*')):
                doc=load(folder/'done.json')
                put(z,prefix+folder.name+'/done.json',(folder/'done.json').read_bytes())
                for filename in ('full.out','events.jsonl'):
                    p=folder/doc['attempt']/filename
                    require(sha(p)==doc['files'][filename],'receipt changed')
                    put(z,prefix+folder.name+'/'+filename,p.read_bytes())

if __name__=='__main__':
    if sys.argv[1]=='pack':pack(*sys.argv[2:])
    else:run(*sys.argv[1:])
