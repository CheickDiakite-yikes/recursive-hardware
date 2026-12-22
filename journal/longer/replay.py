"""Lossless archive and semantic replay, including all restored arms."""
from argparse import ArgumentParser
from functools import lru_cache
import json
from pathlib import Path
import re
from zipfile import ZipFile
import zlib

from journal.device import replay as codec
from pulse.receipts import digest,write
from tools.record import require,save,sha
from . import study as s,totals

NTRIALS=len(s.EXTRA)*len(s.NAMES)*26
ARTIFACTS=('complete.json','events.jsonl','state','trace')


def pack(root):
    """Pack existing successful stages only. Original ARM text hashes are mandatory."""
    archive=root/'traces.zip'
    tmp=root/'traces.partial'
    require(not archive.exists(),'archive exists')
    manifest=(root/'manifest.json').read_bytes()
    require(json.loads(manifest)==s.manifest(),'input drift')
    labels=sorted(p for p in root.iterdir() if p.is_dir())
    require(len(labels)==NTRIALS,'incomplete runs')
    blocks={}
    with ZipFile(tmp,'x') as z:
        write(z,'manifest.json',manifest)
        with ZipFile(s.u.ARCH) as earlier:
            for file in [*s.u.files(),'guest.bin','commands']:
                write(z,'fw/'+file,earlier.read('fw/'+file))
        for i,base in enumerate(labels):
            m=json.loads((base/'complete.json').read_bytes())
            work=base/m['attempt']
            require({str(p.relative_to(base)):sha(p) for p in work.iterdir() if p.is_file()}
                    ==m['files'],'different raw evidence')
            require(not (work/'sim.err').read_bytes(),'simulator error')
            label=base.name
            raw=zlib.decompress((work/'stdout.z').read_bytes())
            require(digest(raw)==json.loads((work/'events.jsonl').read_bytes())['stdout_sha'],
                    'different simulation output')
            write(z,label+'/complete.json',(base/'complete.json').read_bytes())
            for k in ('events.jsonl','state'):
                write(z,label+'/'+k,(work/k).read_bytes())
            write(z,label+'/trace',codec.encode(raw,blocks))
            if (i+1)%52==0:
                print('packed',i+1,'launches',flush=True)
        for data,key in blocks.items():
            write(z,'blocks/'+str(key),data)
    require(tmp.stat().st_size<35*1024**2,'archive budget')
    tmp.rename(archive)
    print(len(blocks),'blocks',archive.stat().st_size,'bytes',sha(archive),flush=True)


def decode(encoded,block):
    # A long trace can exceed the 2 MB call buffer of the short-run decoder.
    # Bound this one by 230,000 operations per arm and one million marker bytes.
    require(len(encoded)<1_000_000,'marker buffer')
    prefix,pair=encoded.split(b'\nD ')
    modes,stream=pair.split(b'\n',1)
    left,right=modes.split()
    ops=0
    def expand(match):
        nonlocal ops
        key,offset=map(int,match.groups())
        data=block(key)
        ops+=len(data)//codec.ROW.size
        require(ops<=230_000 and len(data)%codec.ROW.size==0,'custom operation count')
        return b''.join(b'R %d %d %d %d %d %d %d %d\n' %
                        (t+offset,t+offset+n,*v) for t,n,*v in codec.ROW.iter_unpack(data))
    arm=re.sub(rb'@(\d+) (\d+)\n',expand,stream)
    return prefix+b'\nM '+left+b'\n'+arm+b'M '+right+b'\n'+arm


def restore(z,j,scope,block,fw):
    label=j['label']
    m=json.loads(z.read(label+'/complete.json'))
    attempt=m['attempt']
    require(re.fullmatch('try[0-9]+',attempt) and m['sources']==s.sources(j,scope),'source binding')
    files=m['files']
    require(set(files)=={f'{attempt}/{k}' for k in ('events.jsonl','sim.err','state','stdout.z')}
            and files[f'{attempt}/sim.err']==digest(b''),'file layout')
    def read(k):
        raw=z.read(label+'/'+k)
        require(digest(raw)==files[attempt+'/'+k],'archived file hash')
        return raw
    raw=decode(z.read(label+'/trace'),block)
    # SHA-256 here covers original, uncompressed stdout. Compressed byte
    # layouts are host-specific and checked by pack before publication.
    event=json.loads(read('events.jsonl'))
    cmd=event['command']
    sub=Path(cmd[1]).parent
    require(event['stage']=='sim' and event['exit']==0 and not event.get('timeout')
            and event['timeout_s']==60 and 0<event['wall_s']<=61 and event['peak_rss_bytes']>0
            and digest(raw)==event['stdout_sha'] and cmd[0].endswith('/'+j['board']['path'])
            and sub.name=='sim' and sub.parents[1].name==attempt and sub.parents[2].name==label
            and cmd[1:]==[str(sub/'image.bin'),str(sub/'state'),*j['args']],'launch receipt')
    row=s.verify(j,raw,read('state'),fw)
    require(m['load']==8193 and all(m[k]==row[k] for k in ('ticks','calls','waits')),'counters')
    return row,event


def compute(path):
    archive=path/'traces.zip'
    with ZipFile(archive) as z:
        keys=set(z.namelist())
        require(len(z.namelist())==len(keys) and
                sum(item.file_size for item in z.infolist())<96*1024**2,'archive layout')
        raw=z.read('manifest.json')
        m=s.manifest()
        require(json.loads(raw)==m,'study identity')
        scope=digest(raw)
        fw,cost=s.firmware(z)
        used={'manifest.json'}|{'fw/'+k for k in (*s.u.files(),'guest.bin','commands')}
        with ZipFile(s.u.ARCH) as old:
            require(all(z.read(k)==old.read(k) for k in used if k.startswith('fw/')),'reused firmware')
        @lru_cache(maxsize=2048)
        def block(n):
            key='blocks/'+str(n)
            used.add(key)
            return z.read(key)
        launches=[]
        report=dict(archive=sha(archive),scope=scope,firmware=digest(fw),firmware_bytes=len(fw),
                    firmware_s=cost,extra=m['extra'],launches=NTRIALS,cases={})
        for name in s.NAMES:
            segments={}
            samples={}
            for segment in s.d.intervals():
                key,serial,g,h,span=segment
                seq=segments[key]=[]
                for i in range(len(s.EXTRA)):
                    j=s.job(fw,name,segment,i,m['boards'])
                    used.update(j['label']+'/'+k for k in ARTIFACTS)
                    row,event=restore(z,j,scope,block,fw)
                    seq.append(row['ticks'])
                    launches.append((row,event))
                    for part in row['rounds']:
                        r=part['g']
                        if not r:
                            continue
                        starts=part['starts']
                        slot=totals.slot(r,'P' if serial else str(h))
                        samples.setdefault(slot,set()).update(b-a for a,b in zip(starts,starts[1:]))
            summary=totals.summarize(name,segments,{k:sorted(v) for k,v in samples.items()})
            report['cases'][name]=summary
            totals.show(name,summary)
        require(used==keys and len(launches)==NTRIALS,'archive coverage')
    report['combined']=dict(max_ticks=max(r['ticks'] for r,_ in launches),
                            ticks=sum(r['ticks'] for r,_ in launches),
                            calls=sum(r['calls'] for r,_ in launches),
                            waits=sum(r['waits'] for r,_ in launches),
                            predictions=sum(32*len(p['starts']) for r,_ in launches for p in r['rounds']),
                            sim_s=sum(e['wall_s'] for _,e in launches),
                            peak_child=max(e['peak_rss_bytes'] for _,e in launches))
    print(report['combined'],flush=True)
    return report


def review(path):
    result=compute(path)
    require(result==json.loads((path/'results.json').read_bytes()),'report drift')
    return result


def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument('path',type=Path,nargs='?',default=s.HERE)
    p.add_argument('--pack',action='store_true')
    a=p.parse_args()
    if a.pack:
        pack(a.path)
        result=compute(a.path)
        live=json.loads((a.path/'ticks.json').read_bytes())
        require(all(live[k]==r['segments'] for k,r in result['cases'].items()),'live totals')
        save(a.path/'results.json',result)
    else:
        review(a.path)


if __name__=='__main__':
    main()
