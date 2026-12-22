"""Reconcile the four separate experiment archives into a single cost ledger."""
import json
import sys

from tools.record import require,save,sha
from . import audit, race, serial_run, paired, probes
from .audit import Archive,ROOT,BUNDLE,HZ,RESULTS,NATIVE

REPORT = ROOT/'comparison.json'
COSTS = ('proof','mutant','traffic-build','traffic','synth','pnr7','pack7')


def build():
    base = audit.compute()
    require(json.loads(RESULTS.read_bytes())==base,'primary summary')
    split = race.review(ROOT/'race.zip')
    scalar = paired.replay(ROOT/'paired.zip',BUNDLE)
    other = serial_run.review(ROOT/'serial.zip')
    archive = Archive(ROOT/'serial.zip')
    board = archive.meta['serial']
    charge = {k:e['wall_s'] for k,e in archive.events['serial'].items()}
    charge['generation'] = board['generate_ns']/1e9
    startup = sum(charge[k] for k in COSTS)+charge['generation']
    fw = {key:dict(seconds=sum(e['wall_s'] for e in archive.events[key+'-fw'].values()),
                   bytes=len(archive.data[key+'-fw']['guest.bin'])) for key in other}
    data = {}
    for case,study in base['data'].items():
        target = study['rebuilt']
        order = scalar['summary'][case]
        require([m['delta'] for m in study['marginals']]==order['original_previous_minus_fresh_search']
                and split[case]['masks']==study['history'][1:],'history changed')
        candidate = split[case]['arms']['0']
        controls = split[case]['arms']['1']
        # Different firmware and different hardware. The three-read follow-up
        # tolerates one bad byte per update. Include every read and wait.
        best = other['3'][case]['arms']['0']
        fixed_s = best['with_load']/HZ
        cold = fixed_s+startup+fw['3']['seconds']
        after = target['after_start_s']
        bits = target['bytes']*8
        # This lower bound gives the rebuild free design, verification, routing,
        # memory, inference and transfer. Only seed 7 packing remains.
        pack = sum(base['boards'][f'wired-{mask:02x}']['parts_s']['pack7']
                   for mask in study['history'][1:])
        data[case] = dict(history=study['history'],scalar=order,
            split_fast=candidate,split_reference=controls,
            full_score={k:row[case]['arms'] for k,row in other.items()},
            serial_cold_s=cold,serial_live_s=fixed_s,serial_at_fmax_s=[
                best['with_load']/(r['mhz']*1e6) for r in board['routes']],
            wired_cold_s=target['cold_s'],wired_live_s=after,
            wired_target_s=target['guest_s'],wired_guest_gap_s=target['guest_s']-fixed_s,
            pack_only_s=pack,pack_only_gap_s=pack-fixed_s,
            transfer_bits=bits,all_builds_excess_s=after-fixed_s,
            zero_cost_other_than_pack_still_loses=pack>fixed_s,
            split_reduction=1-candidate['with_load']/controls['with_load'],
            serial_reduction_over_split=1-best['with_load']/candidate['with_load'])
    return dict(serial_board=board['routes'],serial_build_s=charge,
                serial_firmware=fw,serial_startup_s=startup,verification=probes.certify(),
                workload=base['workload'],data=data,
                digests={p.name:sha(p) for p in (BUNDLE,RESULTS,NATIVE,ROOT/'serial.zip',
                                                  ROOT/'paired.zip',ROOT/'race.zip')})


if __name__=='__main__':
    result = build()
    if sys.argv[1:]==['--write']:
        save(REPORT,result)
    else:
        require(not sys.argv[1:] and json.loads(REPORT.read_bytes())==result,'comparison drift')
    for case,t in result['data'].items():
        print(case, t['history'], 'paid histories at 25 MHz, seconds')
        print('   rebuilt', t['wired_live_s'],'fixed', t['serial_live_s'],
              'rebuilt packing alone',t['pack_only_s'])
        print('   cold',t['wired_cold_s'],t['serial_cold_s'])
    print('Primary and follow-up archives agree on every choice.')
