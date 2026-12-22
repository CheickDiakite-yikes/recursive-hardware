"""Compute on the fixed processor first. Only its last output goes to the FPGA tools."""
import json
from pathlib import Path
import sys

from tools.record import require, save, sha
from pulse.receipts import collect, digest
from . import audit, run, serial_run, serial_build
from .chips import name
from .audit import Archive, BUNDLE, ROOT, HZ, SEEDS, LOAD
from .race import CASES

PATH = ROOT/'terminal.zip'
SUMMARY = ROOT/'terminal.json'


def outputs(raw, offset=0):
    """Observable payloads on the fast branch. Count the final tick of each store."""
    result = []
    active = False
    for line in raw.decode().splitlines():
        if line.startswith('M '):
            active = line == 'M 0'
        elif active and line.startswith('E '):
            tag, value, tick, _, _ = map(int, line.split()[1:])
            if tag in (2, 4, 5):
                result.append((tag, value, offset+LOAD+tick+1))
    return result


def choices(events):
    seq = [0] + [v for k,v,t in events if k == 5]
    require(len(seq) == 5 and all(b < 256 and a | b == b and (a^b).bit_count() == 1
                                  for a,b in zip(seq,seq[1:])), 'four legal additions')
    return seq


def build(out):
    # Separate, content-checked stages. G1 through G3 never enter the RTL generator.
    board = serial_build.prepare(out)
    require(board['fit'], 'fixed processor')
    exe = out/'serial'/board['attempt']/'obj/Vsystem'
    serial_run.run_policy(out,exe,3)
    for case in CASES:
        task = out/('3-'+case)
        meta = json.loads((task/'complete.json').read_text())
        trace = (task/meta['attempt']/'sim.out').read_bytes()
        sequence = choices(outputs(trace))
        print('Building final output only', case, sequence, flush=True)
        last = sequence[-1]
        run.fork(out,case,4,'wired',last,last)
    target = out/'terminal.zip'
    if not target.exists():
        collect(out,out/'unused',target)
    return target


def lead(old, new):
    require([p[:2] for p in old] == [p[:2] for p in new], 'different public outputs')
    require(all(all(p[2] < q[2] for p,q in zip(t,t[1:])) for t in (old,new)), 'event times')
    require(len(old) == 158, 'event coverage')
    out = {}
    for k, count, label in [(2,128,'predictions'), (4,26,'scores'), (5,4,'choices')]:
        deltas = [a[2]-b[2] for a,b in zip(old,new,strict=True) if a[0] == k]
        require(len(deltas) == count, 'event count')
        out[label] = dict(n=count,earlier=sum(d>0 for d in deltas),min=min(deltas),max=max(deltas))
    return out


def fixed_fee(parts,seed):
    return sum(parts[k] for k in ('generation','proof','mutant','traffic-build','traffic',
                                     'synth','pnr'+str(seed),'pack'+str(seed)))


def price(primary, comp, case, fresh, fixed, cc, fixed_cc):
    """Always charge all four writes of the serial guest, even the last."""
    obs = primary['data'][case]
    x = comp['data'][case]
    boards = [primary['boards'][name('wired',m)] for m in obs['history']]
    fw = primary['firmware_s']['wired']
    n = x['full_score']['3']['0']['with_load']
    rebuilt = obs['rebuilt']
    rows = []
    for i,seed in enumerate(SEEDS):
        old = rebuilt['build_s'][i]+rebuilt['guest_s']
        old_cold = old+boards[0]['cost_s'][i]+fw
        original = boards[-1]['cost_s'][i]
        serial = comp['serial_board'][i]
        fixed_cold = fixed_fee(comp['serial_build_s'],seed)+comp['serial_firmware']['3']['seconds']
        # Same prices for identical jobs, then repeat with new host prices.
        hybrid = (n+LOAD)/HZ+original+fw
        hybrid_cold = hybrid+fixed_cold
        new = (n+LOAD)/HZ+fresh['cost_s'][i]+cc
        new_cold = new+fixed_fee(fixed,seed)+fixed_cc
        old_at_clock = rebuilt['build_s'][i]+rebuilt['routed_guest_s'][i]
        new_at_clock = (original+fw+n/(serial['mhz']*1e6)
                        +LOAD/(boards[-1]['routes'][i]['mhz']*1e6))
        saved = sum(d['routes'][i]['bytes'] for d in boards[1:-1])
        rows.append(dict(seed=seed,repeated_s=old,once_s=hybrid,
                         lead_s=old-hybrid,cold_repeated_s=old_cold,
                         cold_once_s=hybrid_cold,cold_lead_s=old_cold-hybrid_cold,
                         fresh_once_s=new,fresh_cold_once_s=new_cold,
                         fresh_lead_s=old-new,fresh_cold_lead_s=old_cold-new_cold,
                         lead_at_routed_clocks_s=old_at_clock-new_at_clock,
                         bitstream_bytes_saved=saved,
                         cold_bitstream_bytes_saved=saved+boards[0]['routes'][i]['bytes']-serial['bytes'],
                         lead_if_intermediate_builds_free_s=rebuilt['guest_s']-(n+LOAD)/HZ-fw))
    return rows


def same(a,b,which,keys):
    ids = {}
    for k in keys:
        require(a.data[which][k]==b.data[which][k], 'changed '+which+'/'+k)
        ids[k] = digest(a.data[which][k])
    return ids


def review(path=PATH):
    # Validate the original timelines before using them as prices.
    from .report import build as reconcile
    comp = reconcile()
    require(comp == json.loads((ROOT/'comparison.json').read_bytes()), 'original study changed')
    primary = json.loads(audit.RESULTS.read_bytes())
    ref = Archive(BUNDLE)
    base = Archive(ROOT/'serial.zip')
    exp = Archive(path)
    fixed = exp.meta['serial']
    require(fixed['fit'] and fixed['sources']==base.meta['serial']['sources'], 'new serial core')
    audit.routes(exp, 'serial', fixed)
    exp.steps('serial',list(base.events['serial']))
    proven = exp.data['serial']
    require(b'SUCCESS!' in proven['proof.out'] and b'FAIL!' in proven['mutant.out']
            and b'WITNESS' in proven['traffic.out'] and b'PASS' in proven['traffic.out'],
            'new serial proof')
    bitfiles = ['route'+str(seed)+'.bit' for seed in SEEDS]
    equal = same(base,exp,'serial',bitfiles+['extension.v','contract.v','system.v','debug.v'])
    checks = serial_run.review_policy(exp,fixed,3)
    exp.steps('fw-wired',['compiler','flat'])
    for key,archive in [('3-fw',base),('fw-wired',ref)]:
        require(exp.meta[key]['sources']==archive.meta[key]['sources'],'firmware sources')
        same(archive,exp,key,['guest.bin'])
    fixed_parts = {k:e['wall_s'] for k,e in exp.events['serial'].items()}
    fixed_parts['generation'] = fixed['generate_ns']/1e9
    def cost(key):
        return sum(e['wall_s'] for e in exp.events[key].values())
    coverage = {'serial','fw-wired','3-fw'}
    results = {}
    for case in CASES:
        entry = '3-'+case
        new = outputs(exp.data[entry]['sim.out'])
        seq = choices(new)
        require(seq == primary['data'][case]['history'] and checks[case]['arms']['0']
                == comp['data'][case]['full_score']['3']['0'], 'prefix disagreement')
        start = same(base,exp,entry,['state','image.bin','sim.out'])
        old, elapsed = [], 0
        for g,m in enumerate(seq[:-1]):
            key = run.key_for(case,g,1,'wired',m,m)
            old.extend(outputs(ref.data[key]['sim.out'],elapsed))
            elapsed += audit.total(ref.meta[key])
        require(elapsed+LOAD==primary['data'][case]['rebuilt']['cycles'], 'execution timeline')
        last = seq[-1]
        key = run.key_for(case,4,1,'wired',last,last)
        chip = name('wired',last)
        board = audit.circuit(exp,chip)
        audit.validate_fork(exp,key)
        coverage.update([key,chip,entry])
        end = same(ref,exp,key,['image.bin','state','sim.out'])
        end.update(same(ref,exp,chip,bitfiles+['extension.v','debug.v','system.v']))
        rows = price(primary,comp,case,board,fixed_parts,cost('fw-wired'),cost('3-fw'))
        results[case] = dict(history=seq,event_lead_cycles=lead(old,new),
                             events=[dict(tag=t,value=v,repeated=x,once=y)
                                     for (t,v,x),(_,_,y) in zip(old,new,strict=True)],
                             initial_matches=start,terminal_matches=end,schedules=rows)
    require(coverage==set(exp.meta), 'unexpected build or missing branch')
    return dict(data=results,serial=equal,archive=sha(path),
                commands=sum(len(v) for v in exp.events.values()),
                host_job_s=sum(e['wall_s'] for d in exp.events.values() for e in d.values()),
                peak_job_bytes=max(e['peak_rss_bytes'] for d in exp.events.values() for e in d.values()))


if __name__ == '__main__':
    if len(sys.argv)==2:
        folder = Path(sys.argv[1])
        result = review(build(folder))
        save(folder/'terminal.json',result)
    else:
        require(len(sys.argv)==1,'supply a fresh run folder')
        result = review()
        require(result == json.loads(SUMMARY.read_bytes()),'terminal evidence drift')
    for case,d in result['data'].items():
        print(case,d['event_lead_cycles'],d['schedules'][0])
