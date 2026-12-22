"""Compact the full run without dropping an event or any returned PCPI value.

Duplicate restores must agree byte for byte. Consecutive instruction reports
are shared only when all eight columns agree up to a common timestamp offset.
Unpacking does not call the behavioral oracle. After restoring the original
stdout hash, run the independent checks on the reconstructed transcript.
"""
import argparse
from functools import lru_cache
import json
from pathlib import Path
import re
import struct
from zipfile import ZipFile

from edgepulse import service
from pulse.receipts import digest, write
from tools.record import require, sha
from . import study

ROW = struct.Struct('<IBHIIIIB')
CALLS = re.compile(rb'(?:R [^\n]+\n)+')
FILES = ('complete.json','events.jsonl')
EMPTY = digest(b'')


def encode(text,blocks):
    # Keep all non-PCPI records literally. No reference model is used here.
    prefix,left,right = text.split(b'\nM ')
    a,first = left.split(b'\n',1)
    b,second = right.split(b'\n',1)
    require(first + bytes([10]) == second, 'different duplicate arm')
    def group(match):
        raw = bytearray()
        base = None
        for line in match[0].splitlines():
            start,end,pc,insn,x,y,z,wait = map(int,line[2:].split())
            if base is None:
                base = start
            raw.extend(ROW.pack(start-base,end-start,pc,insn,x,y,z,wait))
        key = blocks.setdefault(bytes(raw),len(blocks))
        return b'@%d %d\n'%(key,base)
    body = CALLS.sub(group,second)
    return prefix+b'\nD '+a+b' '+b+b'\n'+body


def decode(data,block):
    prefix,rest = data.split(b'\nD ')
    modes,body = rest.split(b'\n',1)
    a,b = modes.split()
    length = 0
    def group(match):
        nonlocal length
        k,base = map(int,match.groups())
        raw = block(k)
        length += len(raw)
        require(length < 2_000_000 and len(raw)%ROW.size==0, 'invalid block extent')
        return b''.join(b'R %d %d %d %d %d %d %d %d\n' %
                        (base+r,base+r+d,pc,insn,x,y,z,wait)
                        for r,d,pc,insn,x,y,z,wait in ROW.iter_unpack(raw))
    full = re.sub(rb'@(\d+) (\d+)\n',group,body)
    return prefix+b'\nM '+a+b'\n'+full+b'M '+b+b'\n'+full


def all_labels(names):
    for name in names:
        for key,*_ in study.intervals():
            for n in study.REPEATS:
                yield study.label(name,key,n)


def pack(root):
    path = root/'traces.zip'
    require(not path.exists(),'archive already exists')
    frozen = json.loads((root/'freeze.json').read_bytes())
    require(json.loads((root/'results.json').read_bytes())['freeze']==sha(root/'freeze.json'),
            'wrong local freeze')
    blocks = {}
    temporary = root/'traces.partial'
    with ZipFile(temporary,'x') as z:
        for label in ['fw',*all_labels(frozen['cases'])]:
            base = root/label
            meta = json.loads((base/'complete.json').read_bytes())
            run = base/meta['attempt']
            require({str(f.relative_to(base)):sha(f) for f in run.iterdir() if f.is_file()}
                    == meta['files'],'changed raw artifact')
            write(z,label+'/complete.json',(base/'complete.json').read_bytes())
            write(z,label+'/events.jsonl',(run/'events.jsonl').read_bytes())
            if label == 'fw':
                for k in ['guest.bin','common.h','packed.h']:
                    write(z,label+'/'+k,(run/k).read_bytes())
            else:
                raw = (run/'sim.out').read_bytes()
                packed = encode(raw,blocks)
                # Keep the entire state: includes the job, binary, saved
                # registers and scratch RAM at the real mode read.
                write(z,label+'/state',(run/'state').read_bytes())
                write(z,label+'/trace',packed)
        for raw,num in blocks.items():
            write(z,f'blocks/{num}',raw)
    temporary.rename(path)
    print(len(blocks),'blocks',path.stat().st_size,'archive bytes',sha(path),flush=True)


def metadata(z,label):
    meta = json.loads(z.read(label+'/complete.json'))
    attempt = meta['attempt']
    require(re.fullmatch(r'try[0-9]+',attempt), 'attempt')
    files = {k.removeprefix(attempt+'/'):v for k,v in meta['files'].items()}
    def read(key):
        data = z.read(label+'/'+key)
        require(digest(data) == files[key], 'archived hash '+key)
        return data
    events = read('events.jsonl')
    steps = [json.loads(line) for line in events.splitlines()]
    require(all(r['exit']==0 and not r.get('timeout') and r['timeout_s']==60 and
                0<r['wall_s']<=61 and r['peak_rss_bytes']>0 and
                files[r['stage']+'.err']==EMPTY and files[r['stage']+'.out']==r['stdout_sha']
                for r in steps),'command status')
    return meta,files,read,events,steps


def firmware(z,scope):
    meta,files,read,events,steps = metadata(z,'fw')
    directory = Path(steps[0]['command'][-1]).parent
    require(directory.name == meta['attempt'] and directory.parent.name == 'fw'
            and steps[0]['command']==study.compile_args(directory)
            and steps[1]['command']==['python3','-B','tools/flat.py',str(directory/'guest.elf'),
                                     str(directory/'guest.bin')]
            and meta['sources']==dict(scope=scope)
            and files['compiler.out']==files['flat.out']==EMPTY,'firmware provenance')
    for name,content in study.headers().items():
        require(read(name)==content,'extracted source')
    fw = read('guest.bin')
    require(digest(fw)==meta['firmware'] and len(fw)==meta['bytes']<0x4800,'firmware size')
    return fw,directory.parent.parent,study.compile_cost(events),steps


def trial(z,block,label,root,sources,fw,inputs,ref,serial,g,h,span,n):
    meta,files,read,events,steps = metadata(z,label)
    require(len(steps)==1 and steps[0]['stage']=='sim','command sequence')
    board = sources['boards'][study.chip(serial,ref,h)]
    require(meta['sources']==dict(scope=sources['freeze'],exe=board['sha256'],
                                  firmware=sources['firmware'],label=label),'processor mismatch')
    ram,end = study.ram(fw,inputs,g,h,span,n,ref['history'])
    require(files['image.bin']==digest(ram) and ram[:0x7800] in read('state'),'checkpoint or job')
    cmd = steps[0]['command']
    base = root/label/meta['attempt']
    require(cmd[0].endswith('/'+board['path']) and cmd[1:]==[
        str(base/'image.bin'),str(base/'state'),*study.args(serial,end,g,h,span,n)],'invocation')
    raw = decode(z.read(label+'/trace'),block)
    require(files['sim.out']==digest(raw),'trace changed')
    row = study.check(raw.decode(),fw,inputs,ref,serial,g,h,span,n)
    require(meta['record']==row,'launch numbers')
    return row,steps[0]


def review(path,extra=study.EXTRA,primary=service.PRIMARY,serial_path=service.SERIAL):
    manifest = study.jobs(extra,primary,serial_path)
    require(json.loads((path/'freeze.json').read_bytes()) == manifest,'study inputs')
    scope = sha(path/'freeze.json')
    expected = json.loads((path/'results.json').read_bytes())
    names = list(all_labels(manifest['cases']))
    used = set()
    with ZipFile(path/'traces.zip') as z:
        keys = set(z.namelist())
        require(len(keys)==len(z.namelist()) and
                sum(i.file_size for i in z.infolist())<128*1024**2,'archive layout')
        fw,root,cost,events = firmware(z,scope)
        results = dict(tag=study.TAG,freeze=scope,firmware=digest(fw),firmware_bytes=len(fw),
                       firmware_s=cost,cases={})
        sources = dict(freeze=scope,firmware=digest(fw),boards=manifest['boards'])

        @lru_cache(maxsize=2048)
        def block(num):
            used.add(f'blocks/{num}')
            return z.read(f'blocks/{num}')

        for name,job in study.suite(extra).items():
            inputs = study.example(job)
            ref = study.reference(inputs)
            records = {}
            for key,serial,g,h,span in study.intervals():
                records[key] = []
                for n in study.REPEATS:
                    label = study.label(name,key,n)
                    row,event = trial(z,block,label,root,sources,fw,inputs,ref,serial,g,h,span,n)
                    records[key].append(row)
                    events.append(event)
            row = study.assemble(job['case'],ref,records)
            results['cases'][name] = row
            require(expected['cases'][name] == row,'history totals')
            print(name,'marginal discrepancies',len(row['mismatches']),row['slopes'],flush=True)
        required = {name+'/'+f for name in names for f in (*FILES,'state','trace')}
        required.update('fw/'+f for f in (*FILES,'guest.bin','common.h','packed.h'))
        require(required|used == keys and results==expected,'missing stage or result')
    print(len(names),'launches',len(events),'commands',
          sum(t['wall_s'] for t in events),'summed seconds',
          max(t['peak_rss_bytes'] for t in events),'largest child bytes')
    return results


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path,nargs='?',default=study.HERE)
    p.add_argument('--pack',action='store_true')
    p.add_argument('--extra',type=Path,default=study.EXTRA)
    p.add_argument('--primary',type=Path,default=service.PRIMARY)
    p.add_argument('--serial',type=Path,default=service.SERIAL)
    a = p.parse_args()
    if a.pack:
        pack(a.root)
    review(a.root,a.extra,a.primary,a.serial)


if __name__ == '__main__':
    main()
