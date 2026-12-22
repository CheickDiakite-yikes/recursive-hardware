"""Post-hoc explanation and independent perturbations of the measured traces."""
import json
import struct
from zipfile import ZipFile

from edgepulse import service
from tools.record import require
from . import study


def code(firmware, sites, method, kind):
    # Decode RV32I immediate shifts and register ANDs in each of the ten
    # unrolled score slots, stopping before the next call or at the tail.
    expected = {
        ('wired','pack4'): ['slli 4'], ('serial','pack4'): ['srli 20','and'],
        ('wired','pack24'): ['slli 24'], ('serial','pack24'): ['and'],
        ('wired','direct'): [], ('serial','direct'): ['and'],
    }[kind,method]
    for start,stop in zip(sites, sites[1:]+[sites[-1]+48], strict=True):
        observed = []
        for pc in range(start+4,stop,4):
            word, = struct.unpack_from('<I',firmware,pc)
            op,f = word & 127,(word>>12) & 7
            if op == 19 and f in (1,5):
                observed.append(f"{'slli' if f == 1 else 'srli'} {word >> 20}")
            if op == 51 and f == 7 and word >> 25 == 0:
                observed.append('and')
        require(observed == expected,'compiled field alignment changed')


def relative(text,kind):
    modes = service.MODES[kind]
    records = service.parse(text,modes)[int(modes[0])]
    calls = []
    stores = []
    for tag,v in records:
        if tag == 'E' and v[0] == 3:
            tick,retired = v[2:4]
            calls.clear()
        elif tag == 'R':
            calls.append(v[1])
        elif tag == 'E' and v[0] == 2:
            stores.append(v[2]-tick)
        elif tag == 'E' and v[0] == 8:
            return [t-tick for t in calls], stores, v[3]-retired
    raise ValueError('missing end of service')


def differences(pair, method):
    # Every prediction follows ten comparisons. Measure relative to marker 3.
    call,store,ret = pair['wired']
    c2,s2,r2 = pair['serial']
    n = 10*study.BATCH
    step = dict(pack4=9,pack24=-5,direct=5)[method]
    require(len(call) == n and len(store) == study.BATCH and
            [y-x for x,y in zip(call,c2,strict=True)] == [5+j*step for j in range(n)] and
            [y-x for x,y in zip(store,s2,strict=True)] ==
            [4+10*j*step for j in range(1,study.BATCH+1)] and
            r2-ret == (1 if method == 'pack24' else n+1), 'intermediate time changed')


def reject(f, reason):
    try:
        f()
    except ValueError as e:
        require(str(e) == reason, f'unexpected rejection {e}')
    else:
        raise ValueError('missed negative control')


def corrupt(text,fw,gap):
    # Change BOTH duplicates identically to get past duplicate-equality.
    def edit(token, index, field):
        lines = text.splitlines()
        for run in ('M 0','M 2'):
            start = lines.index(run)
            stop = next(i for i in range(start,len(lines)) if lines[i].startswith('Z '))
            pos = [i for i in range(start,stop) if lines[i].startswith(token)][index]
            parts = lines[pos].split()
            parts[field] = str(int(parts[field]) ^ 1)
            lines[pos] = ' '.join(parts)
        return '\n'.join(lines)

    for signature in [('R ',1,7),('R ',4,5),('R ',4,7),('R ',4,8)]:
        reject(lambda:study.audit(edit(*signature),fw,gap,'direct','serial'),'instruction mismatch')
    reject(lambda:study.audit(edit('E 2 ',0,2),fw,gap,'direct','serial'),
           'incorrect event or timing')
    reject(lambda:study.audit(text.replace('E 2 ','E 1 ',1),fw,gap,'direct','serial'),
           'checkpoint or duplicate control')


def main():
    archive = study.HERE/'traces.zip'
    rows = study.review(archive)
    require(study.summary(rows) == json.loads((study.HERE/'results.json').read_bytes()),'table')
    with ZipFile(archive) as z:
        fw = z.read('guest.bin')
        for gap in study.gaps(service.PRIMARY,service.SERIAL):
            row = rows[gap.name]
            require(row['method'] == dict(wired='direct',serial='pack24'),'fastest layout')
            for method,pair in row['methods'].items():
                times = {}
                for kind,values in pair.items():
                    code(fw,values['sites'],method,kind)
                    text = z.read(f'{gap.name}-{method}-{kind}.out').decode()
                    times[kind] = relative(text,kind)
                    require((values['install'],values['boot']) ==
                            (146 if kind == 'serial' else 0,60),'setup')
                    if (gap.name,method,kind) == ('optical-1','direct','serial'):
                        corrupt(text,fw,gap)
                differences(times,method)
    print('Checked 27 method pairs, 8,640 retirement offsets, 864 prediction offsets, 6 faults.')


if __name__ == '__main__':
    main()
