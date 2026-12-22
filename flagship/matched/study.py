"""Whole-core service diagnostic on the three intermediate Pulse II prefixes."""
from argparse import ArgumentParser
from dataclasses import dataclass
import json
from pathlib import Path
import struct
from zipfile import ZipFile

from edgepulse import oracle, service
from edgepulse.chips import FILES, LOCK, guard
from edgepulse.fault import FLAGS
from edgepulse.run import dataset, key_for, memory
from edgepulse.serial_build import SOURCES
from pulse.receipts import digest, write
from tools.record import Run, require, save, sha

HERE = Path('flagship/matched')
TAG = 'matched-service-1'
GAPS = (1, 2, 3)
BATCH = 32
LOAD = 8193


def program():
    # Leave the marker payload 4 unchanged. It labels the harness, not the gap.
    src = Path('edgepulse/service.c').read_text()
    require(src.count('128') == 2 and 'i<128' in src and 'service!=128' in src, 'kernel drift')
    return src.replace('128', str(BATCH)).encode()


def board(z, name):
    m = json.loads(z.read(name+'/complete.json'))
    is_serial = name == 'serial'
    sources = m['sources'] if is_serial else m['sources']['files']
    require(sources == {p: sha(p) for p in (SOURCES if is_serial else FILES)}, 'board inputs')
    require(m['fit'] and [r['seed'] for r in m['routes']] == LOCK['route_seeds'] and
            all(r['mhz'] >= LOCK['common_mhz'] and all(r[k] <= cap for k, cap in LOCK['cap'].items())
                for r in m['routes']), 'placement or cap')
    if not is_serial:
        require(m['kind'] == 'wired' and m['mask'] == int(name[-2:], 16), 'wired mask')
    key = m['attempt'] + '/obj/Vsystem'
    return dict(path=name+'/'+key, sha256=m['files'][key])


def archived(z, key, expected_ram):
    """Read mode zero of an actual search. Ignore the original program area."""
    require(z.read(key+'/image.bin')[0x4800:] == expected_ram[0x4800:], 'archived examples')
    trace = z.read(key+'/sim.out')
    require(trace.count(b'\nM 0\n') == 1, 'original mode')
    arm = trace.split(b'\nM 0\n')[1].split(b'\nZ ', 1)[0]
    events = [tuple(map(int, line.split()[1:4])) for line in arm.splitlines()
              if line.startswith(b'E ')]
    choices = [v for k,v,_ in events if k == 5]
    spans = []
    for i,(tag,index,t) in enumerate(events):
        if tag != 3:
            continue
        segment = events[i+1:i+1+BATCH]
        end, stage, stop = events[i+1+BATCH]
        require(end == 8 and stage == index == len(spans) and all(k == 2 for k,_,_ in segment),
                'service boundary')
        spans.append(([v for _,v,_ in segment],stop-t))
    require(len(spans) == len(choices), 'missing archived stage')
    return choices,spans


@dataclass
class Gap:
    case: str
    number: int
    mask: int
    centers: tuple
    rows: list
    predictions: list
    old: dict
    boards: dict

    @property
    def name(self):
        return f'{self.case}-{self.number}'

    def image(self, fw, method):
        # No labels. The first word stays zero on both sides. The harness
        # gets the processor selector at the mode read after the checkpoint.
        payload = struct.pack('<6I10Q32Q', 0,1,BATCH,0,self.mask,service.VARIANTS[method],
                              *self.centers, *(x for x,_ in self.rows))
        require(0 < len(fw) < 0x4800 and 0x4800+len(payload) <= 0x7800, 'RAM extent')
        return (fw.ljust(0x4800,b'\0')+payload).ljust(32768,b'\0'), 0x4800+len(payload)


def gaps(primary, serial):
    guard()
    with ZipFile(primary) as w, ZipFile(serial) as s:
        rival = board(s, 'serial')
        for case in service.CASES:
            c,windows,rows,_ = dataset(case)
            choices,spans = archived(s,'3-'+case,memory(b'',0,0,windows,rows,c)[0])
            require(len(choices) == 4, 'four observed choices')
            prior = 0
            for g,mask in enumerate(choices[:3], 1):
                require(mask.bit_count() == g and mask & prior == prior, 'invalid prefix')
                prior = mask
                batch = rows[g]
                want = oracle.predictions(batch,c,mask)
                key = key_for(case,g,1,'wired',mask,mask)
                job = memory(b'',mask,mask,[windows[g]],[batch],c)[0]
                follow,original = archived(w,key,job)
                require(follow == [choices[g]] and len(batch) == BATCH and
                        original[0][0] == want == spans[g][0], 'original outputs')
                yield Gap(case,g,mask,c,batch,want,
                          dict(wired=original[0][1],serial=spans[g][1]),
                          dict(wired=board(w,f'wired-{mask:02x}'),serial=rival))


def audit(text, fw, gap, method, kind):
    """Verify both restores, timing, opcode words, operands, returns and waits."""
    modes = service.MODES[kind]
    traces = service.parse(text, modes)
    serial = kind == 'serial'
    (e,start),(z,(boot,n,ops,loads,stores,fetch,waits)) = traces[7]
    require(e == 'E' and z == 'Z' and start == (1,1,boot-1,n,0) and ops == waits == 0
            and boot > n > 0 and fetch >= n and stores > 0 and loads+stores+fetch <= boot,
            'boot')
    records = iter(traces[int(modes[0])])
    custom = stalled = retired = used = 0
    last = event_tick = boot-1

    def take(key):
        tag,values = next(records, (None,None))
        require(tag == key, 'expected '+key)
        return values

    def marker(tag, value):
        nonlocal last, event_tick, retired, used
        k,v,t,r,count = take('E')
        require((k,v,count) == (tag,value,custom) and t > last and
                custom-used+1 <= r-retired <= t-event_tick, 'incorrect event or timing')
        last = event_tick = t
        retired, used = r, custom
        return t

    def operation(op, d):
        nonlocal custom, stalled, last
        first,end,pc,insn,a,b,result,wait = take('R')
        expected = 0 if op == 2 else service.read_word(d,gap.mask,serial)
        require(first > last and wait == int(serial and op == 0) and end == first+3+wait
                and pc % 4 == 0 and pc+4 <= len(fw) and struct.unpack_from('<I',fw,pc)[0] == insn
                and insn & 0x707f == 43 and insn & 0xf80 and insn >> 25 == op
                and (b << 32 | a) == d and result == expected, 'instruction mismatch')
        custom += 1
        stalled += wait
        last = end
        return pc

    install = 0
    if serial:
        start = marker(5,gap.mask)
        operation(2,gap.mask)
        for _ in range(3):
            operation(0,0x10000ff00 | gap.mask)
        install = marker(9,gap.mask)-start
    marker(6,service.VARIANTS[method])
    start = marker(3,4)
    base, prior_waits = custom, stalled
    sites = None
    for (x,_),digit in zip(gap.rows,gap.predictions,strict=True):
        pcs = [operation(0,x^c) for c in gap.centers]
        if sites is None:
            sites = pcs
        require(pcs == sites and len(set(pcs)) == 10, 'unrolled call sites')
        marker(2,digit)
    elapsed = marker(8,4)-start
    marker(7,0)
    cycles,n,ops,loads,stores,fetch,waits = take('Z')
    require(next(records,None) is None and cycles+boot == last+1 and cycles > n == retired
            and ops == custom and custom-base == BATCH*10 and waits == stalled
            and stalled-prior_waits == BATCH*10*int(serial)
            and loads >= 2*BATCH and stores >= BATCH+4+2*serial and fetch >= n
            and loads+stores+fetch <= cycles and cycles+boot+LOAD <= LOCK['limit_cycles'],
            'counter mismatch')
    return dict(service=elapsed, install=install, boot=boot, total=LOAD+boot+cycles,
                calls=custom-base, waits=stalled-prior_waits, sites=sites)


def sources(primary, serial):
    info = service.sources(primary, serial)
    info['files'].update({str(f):sha(f) for f in
                          [HERE/'PLAN.md', HERE/'study.py', 'edgepulse/fault.py']})
    return info


def execute(root, primary, serial, wired_root, serial_root):
    r = Run(root)
    (root/'kernel.c').write_bytes(program())
    r.call('compiler',*FLAGS,root/'kernel.c','-o',root/'guest.elf',timeout=30)
    r.call('flat','python3','-B','tools/flat.py',root/'guest.elf',root/'guest.bin',timeout=30)
    fw = (root/'guest.bin').read_bytes()
    names = ['kernel.c','guest.bin','events.jsonl']
    for gap in gaps(primary,serial):
        for method in service.VARIANTS:
            name = gap.name+'-'+method
            ram,end = gap.image(fw,method)
            image = root/(name+'.bin')
            image.write_bytes(ram)
            for kind,board_info in gap.boards.items():
                exe = (wired_root if kind == 'wired' else serial_root)/board_info['path']
                require(sha(exe) == board_info['sha256'], 'simulator identity')
                label = name+'-'+kind
                text = r.call(label,exe,image,root/(label+'.state'),
                              *service.args(gap.case,kind,end),timeout=30)
                audit(text,fw,gap,method,kind)
                names.extend([label+'.out',label+'.state'])
    manifest = dict(tag=TAG,sources=sources(primary,serial),files={k:sha(root/k) for k in names})
    save(root/'manifest.json',manifest)
    with ZipFile(root/'traces.zip','x') as z:
        for name in names+['manifest.json']:
            write(z,name,(root/name).read_bytes())


def review(path, primary=service.PRIMARY, serial=service.SERIAL):
    with ZipFile(path) as z:
        require(len(set(z.namelist())) == len(z.namelist()) and
                sum(i.file_size for i in z.infolist()) < 8*1024**2, 'archive layout')
        meta = json.loads(z.read('manifest.json'))
        files = {k:z.read(k) for k in z.namelist() if k != 'manifest.json'}
    require(meta == dict(tag=TAG,sources=sources(primary,serial),
                         files={k:digest(data) for k,data in files.items()}), 'archive digest')
    require(files['kernel.c'] == program(), 'changed service source')
    fw = files['guest.bin']
    events = [json.loads(line) for line in files['events.jsonl'].splitlines()]
    root = Path(events[0]['command'][-1]).parent
    steps = dict(compiler=FLAGS+[str(root/'kernel.c'),'-o',str(root/'guest.elf')],
                 flat=['python3','-B','tools/flat.py',str(root/'guest.elf'),str(root/'guest.bin')])
    require(all(e['exit'] == 0 and not e.get('timeout') and e['timeout_s'] == 30 and
                0 < e['wall_s'] <= 31 and e['peak_rss_bytes'] > 0 for e in events), 'failed run')
    require([e['command'] for e in events[:2]] == list(steps.values()), 'compiler command')
    expected = {'kernel.c','guest.bin','events.jsonl'}
    results = {}
    for gap in gaps(primary,serial):
        row = dict(mask=gap.mask, original=gap.old, predictions=gap.predictions,
                   boards=gap.boards, methods={})
        for method in service.VARIANTS:
            name = gap.name+'-'+method
            ram,end = gap.image(fw,method)
            pair = {}
            for kind,board_info in gap.boards.items():
                label = name+'-'+kind
                ev = events[len(steps)]
                steps[label] = ev['command']
                text = files[label+'.out']
                expected.update([label+'.out',label+'.state'])
                require(ev['command'][0].endswith('/'+board_info['path']) and
                        ev['command'][1:] == [str(root/(name+'.bin')), str(root/(label+'.state')),
                                              *service.args(gap.case,kind,end)] and
                        ram[:0x7800] in files[label+'.state'] and digest(text) == ev['stdout_sha'],
                        'checkpoint, transcript or command')
                pair[kind] = audit(text.decode(),fw,gap,method,kind)
            row['methods'][method] = pair
        best = {k:min(service.VARIANTS,key=lambda m:row['methods'][m][k]['service'])
                for k in service.MODES}
        row['best'] = {k:row['methods'][v][k]['service'] for k,v in best.items()}
        row['method'] = best
        results[gap.name] = row
    require(expected == set(files) and list(steps) == [e['stage'] for e in events], 'missing stage')
    require(list(results) == [f'{c}-{g}' for c in service.CASES for g in GAPS], 'gap coverage')
    return results


def summary(results):
    keys = ['original',*service.VARIANTS,'best']
    out = {}
    for name,row in results.items():
        pairs = {m:{k:p['service'] for k,p in pair.items()} for m,pair in row['methods'].items()}
        pairs.update(original=row['original'],best=row['best'])
        out[name] = {key:[pairs[key][kind] for kind in ('wired','serial')] for key in keys}
    wins = {}
    for key in keys:
        delta = [row[key][1]-row[key][0] for row in out.values()]
        wins[key] = dict(wired=sum(x > 0 for x in delta),serial=sum(x < 0 for x in delta),
                         ties=delta.count(0), serial_minus_wired=delta)
    return dict(order=['wired','serial'],ticks=out,comparisons=wins)


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument('--run',type=Path)
    p.add_argument('--wired-root',type=Path,default=Path('runs/edge-v1'))
    p.add_argument('--serial-root',type=Path,default=Path('runs/edge-complete'))
    p.add_argument('--primary',type=Path,default=service.PRIMARY)
    p.add_argument('--serial',type=Path,default=service.SERIAL)
    args = p.parse_args()
    base = args.run or HERE
    if args.run:
        execute(base,args.primary,args.serial,args.wired_root,args.serial_root)
    rows = review(base/'traces.zip',args.primary,args.serial)
    result = summary(rows)
    if args.run:
        save(base/'results.json',result)
    else:
        require(result == json.loads((base/'results.json').read_bytes()), 'table drift')
    print('Each entry is wired / programmable in service ticks')
    for name,row in result['ticks'].items():
        print(name,*(f'{k}={x}/{y}' for k,(x,y) in row.items()))
    for key,values in result['comparisons'].items():
        print(key,values)


if __name__ == '__main__':
    main()
