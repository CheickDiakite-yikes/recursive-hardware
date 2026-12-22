"""Repeated G4 service sensitivity. Repeated batches are projections."""
import json
from math import ceil, isfinite
from zipfile import ZipFile
import sys
from tools.record import require, sha, save
from . import service, terminal
from .audit import ROOT, HZ

BUNDLE = ROOT/'service.zip'
SUMMARY = ROOT/'horizon.json'


def crossing(gap_s, saving_cycles):
    require(isfinite(gap_s) and type(saving_cycles) is int, 'invalid time')
    if gap_s <= 0:
        return 0
    if saving_cycles <= 0:
        return None
    n = ceil(gap_s*HZ/saving_cycles)
    require((n-1)*saving_cycles < gap_s*HZ <= n*saving_cycles, 'integer threshold')
    return n


def project(row, prices, fixed_s):
    a, b = row['wired'], row['serial']
    require(a['service_ops'] == b['service_ops'] == b['service_waits'] == 1280
            and a['service_waits'] == 0 and row['rows'] == 128, 'service schedule')
    delta = b['service']-a['service']
    overhead = (a['with_load']-a['service']) - (b['with_load']-b['service'])
    gaps = {}
    for label,field in [('repeated','repeated_s'),('once','once_s')]:
        gap = prices[field]-fixed_s+overhead/HZ
        n = crossing(gap,delta)
        gaps[label] = dict(extra_setup_s=gap, batches=n,
                           drawings=None if n is None else n*row['rows'],
                           resident_endpoint_batches=crossing(prices[field]-fixed_s,delta))
    return dict(cycles={method:{k:v[k]['service'] for k in ('wired','serial')}
                        for method,v in row['variants'].items()},
                best_methods=[a['method'],b['method']], saving_per_batch_cycles=delta,
                extra_service_setup_cycles=overhead, savings_s=delta/HZ, vs_fixed=gaps)


def compute():
    checks = service.review(BUNDLE)
    prefix = json.loads(terminal.SUMMARY.read_bytes())
    compare = json.loads((ROOT/'comparison.json').read_bytes())
    with ZipFile(BUNDLE) as z:
        jobs = [json.loads(line) for line in z.read('events.jsonl').splitlines()]
    data = {}
    for name, item in checks.items():
        prior = prefix['data'][name]
        prices = prior['schedules'][0]
        require(item['mask']==prior['history'][-1] and prices['seed']==7, 'different terminal')
        data[name] = project(item, prices, compare['data'][name]['serial_live_s'])
    return dict(data=data, inputs={f.name:sha(f) for f in [
        BUNDLE,terminal.SUMMARY,ROOT/'comparison.json']},
        shared_service_firmware_s=sum(v['wall_s'] for v in jobs[:2]))


if __name__ == '__main__':
    out = compute()
    if sys.argv[1:]==['--write']:
        save(SUMMARY,out)
    else:
        require(not sys.argv[1:] and out == json.loads(SUMMARY.read_bytes()), 'service prices')
    for case,row in out['data'].items():
        print(case, row['saving_per_batch_cycles'], 'cycles per 128',row['vs_fixed'])
