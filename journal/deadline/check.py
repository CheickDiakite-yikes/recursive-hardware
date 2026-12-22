"""Replay all custom calls, emitted incumbents and integer deadline spans."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
import struct
from zipfile import ZipFile

from journal.device import replay,study as d
from pulse.receipts import digest
from tools.record import require,save,sha
from . import study as s


def parse(text,serial):
    arms = {}
    active = None
    for line in text.splitlines():
        kind,*fields = line.split()
        v = tuple(map(int,fields))
        require(len(v)==dict(M=1,E=5,R=8,Z=7).get(kind) and
                all(0<=x<2**32 for x in v),'trace shape')
        if kind=='M':
            require(active is None and v[0] not in arms,'duplicate mode')
            active=v[0]
            arms[active]=[]
        else:
            require(active is not None,'stray event')
            arms[active].append((kind,v))
            if kind=='Z':
                active=None
    a,b = (2,3) if serial else (1,4)
    require(active is None and list(arms)[0]==7 and arms[a]==arms[b] and
            set(arms)==({2,3,7} if serial else {0,1,4,7}),'sham or order')
    return arms


def check_arm(events,mode,j,fw,boot):
    stream = iter(events)
    def get(tag):
        event,fields=next(stream,(None,None))
        require(event==tag,'missing '+tag)
        return fields

    prior=last=boot-1
    retired=calls=waits=at_marker=0
    serial=mode==2
    mask=j['mask']
    old=mask.bit_length()-1

    def op(k,word,want):
        nonlocal calls,last,waits
        begin,end,pc,insn,a,b,answer,wait=get('R')
        require(begin>last and wait==int(serial and k!=2) and end==begin+3+wait and
                pc%4==0 and pc+4<=len(fw) and struct.unpack_from('<I',fw,pc)[0]==insn and
                insn&0x707f==43 and insn&0xf80 and insn>>25==k and (a|b<<32)==word and
                answer==want,'wrong custom operation')
        last=end
        calls+=1
        waits+=wait

    def marker(tag,value):
        nonlocal last,prior,retired,at_marker
        k,v,t,r,c=get('E')
        require((k,v,c)==(tag,value,calls) and t>last and
                calls-at_marker+1<=r-retired<=t-prior,'wrong marker or incumbent')
        prior=last=t
        retired,at_marker=r,calls
        return d.LOAD+t+1

    if serial:
        op(2,mask,0)
        for _ in range(3):
            probe=0x10000ff00|mask
            op(0,probe,d.result(probe,mask,True))
    high,win=-1,None
    reports=[]
    for k,score in j['scores'].items():
        for word,_ in j['rows']:
            for center in j['centers']:
                delta=word^center
                if serial:
                    op(k//4,delta,d.result(delta,mask,True,k//4))
                else:
                    terms=d.layers(delta)
                    if mode==0:
                        op(0,delta,delta.bit_count()+terms[old].bit_count())
                        both=terms[k]
                    else:
                        op(2,delta,delta.bit_count())
                        both=terms[k] | (terms[old]<<32)
                    op(2,both,both.bit_count())
        if score>high:
            high,win=score,k
        ticks=marker(4,(k<<24)|(score<<16)|(win<<8)|high)
        reports.append(dict(k=k,correct=score,incumbent=win,best=high,ticks=ticks))
    emitted=marker(5,mask|1<<win)
    end=marker(7,0)
    cycles,r,c,loads,stores,fetch,w=get('Z')
    require(next(stream,None) is None and end==cycles+boot+d.LOAD<=s.LIMIT and
            cycles>retired==r and (c,w)==(calls,waits) and loads>0 and
            stores>=9 and fetch>=r and loads+stores+fetch<=cycles,'terminal counters')
    return dict(scores=reports,emit=emitted,ticks=end,calls=calls,waits=waits)


def sweep(methods):
    # Closed integer intervals. A score can first be used at its completed store.
    cuts = {0}
    for arm in methods.values():
        cuts.update(r['ticks'] for r in arm['scores'])
    stop = max(cuts)
    cuts = sorted(cuts|{stop+1})
    counts = Counter(dict(empty=0,enabled_only=0,bypass_only=0,same=0,different=0))
    intervals=[]
    for start,after in zip(cuts,cuts[1:]):
        winners = {}
        for name,arm in methods.items():
            complete=[r for r in arm['scores'] if r['ticks']<=start]
            winners[name]=complete[-1]['incumbent'] if complete else None
        a,b=winners['enabled'],winners['bypass']
        if a is None:
            verdict = 'empty' if b is None else 'bypass_only'
        elif b is None:
            verdict = 'enabled_only'
        else:
            verdict = 'same' if a==b else 'different'
        counts[verdict]+=after-start
        if intervals and winners==intervals[-1]['winners']:
            intervals[-1]['last']=after-1
        else:
            intervals.append(dict(first=start,last=after-1,winners=winners,status=verdict))
    require(sum(counts.values())==stop+1 and intervals[-1]['status']=='same','coverage')
    return dict(last=stop,counts=dict(counts),intervals=intervals)


def compute(path):
    info=s.inputs()
    archive=path/'traces.zip'
    result=dict(archive=sha(archive),cases={})
    with ZipFile(archive) as z:
        used={'manifest.json'}
        require(len(set(z.namelist()))==len(z.namelist()) and
                sum(x.file_size for x in z.infolist())<30*1024**2,'archive limits')
        raw=z.read('manifest.json')
        require(json.loads(raw)==info,'input or source change')
        scope=digest(raw)

        def load(label):
            meta,files,read,events,steps=replay.metadata(z,label)
            used.add(label+'/complete.json')
            for k in files:
                if label=='fw' and k=='guest.elf':
                    continue
                read(k)
                used.add(label+'/'+k)
            return meta,read,steps

        m,read,steps=load('fw')
        fw=read('guest.bin')
        folder=Path(steps[0]['command'][-1]).parent
        root=folder.parents[1]
        require(m['sources']==dict(scope=scope) and m['firmware']==digest(fw) and
                0<len(fw)<0x4800 and read('common.h')==d.headers()['common.h'] and
                len(steps)==2 and steps[0]['command']==s.compiler(folder) and
                steps[1]['command']==['python3','-B','tools/flat.py',str(folder/'guest.elf'),
                                      str(folder/'guest.bin')],'wrong build')
        result.update(firmware=digest(fw),firmware_bytes=len(fw),scope=scope)
        negative=False
        for name in s.CASES:
            j=s.job(name,fw)
            methods,states={},{}
            for label,board,args in s.launches(j,info['boards'],name):
                serial=label.endswith('serial')
                meta,read,steps=load(label)
                base=root/label/meta['attempt']
                cmd=steps[0]['command']
                state=read('state')
                require(len(steps)==1 and steps[0]['stage']=='sim' and
                        cmd[0].endswith('/'+board['path']) and
                        cmd[1:]==[str(base/'image.bin'),str(base/'state'),*args] and
                        meta['sources']==dict(scope=scope,exe=board['sha256'],firmware=digest(fw),label=label)
                        and read('image.bin')==j['image'] and j['image'][:0x7800] in state,'fork binding')
                states['P' if serial else 'wired']=digest(state)
                arms=parse(read('sim.out').decode(),serial)
                (e,first),(z0,counters)=arms[7]
                boot,r,c,loads,stores,fetch,w=counters
                require(e=='E' and z0=='Z' and first==(1,1,boot-1,r,0) and
                        boot>r>0 and w==c==0 and stores and loads+stores+fetch<=boot,'checkpoint')
                for mode in ((2,) if serial else (0,1)):
                    methods[('enabled','bypass','P')[mode]]=check_arm(arms[mode],mode,j,fw,boot)
                if name=='optical' and not serial:
                    corrupted=arms[0].copy()
                    at=next(i for i,(key,_) in enumerate(corrupted) if key=='E')
                    tag,v,*rest=corrupted[at][1]
                    corrupted[at]=('E',(tag,v^(1<<8),*rest))
                    try:
                        check_arm(corrupted,0,j,fw,boot)
                    except ValueError as exc:
                        negative=str(exc)=='wrong marker or incumbent'
            row=dict(mask=j['mask'],states=states,image=digest(j['image']),methods=methods,
                     packed_P_emission=j['old']['emit'],**sweep(methods))
            result['cases'][name]=row
            print(name,row['counts'],row['intervals'])
        require(negative and used==set(z.namelist()),'negative control or archive shape')
        result['wrong_incumbent_rejected']=negative
    return result


def review(path):
    result=compute(path)
    require(result==json.loads((path/'results.json').read_bytes()),'different summary')
    return result


def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument('--save',type=Path)
    a=p.parse_args()
    if a.save:
        save(a.save/'results.json',compute(a.save))
    else:
        review(s.HERE)


if __name__=='__main__':
    main()
