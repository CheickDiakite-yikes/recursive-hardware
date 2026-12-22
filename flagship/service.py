"""A final comparison for arbitrary extra batches within each of the three gaps."""
from fractions import Fraction
from math import ceil
from pathlib import Path
import json
import sys
from zipfile import ZipFile

from edgepulse import serial_run
from tools.record import save, require, sha
from .schedules import HZ, LOAD, PATH as LEDGER, LABELS

PATH = Path('flagship/service.json')
WIRED = Path('edgepulse/evidence.zip')
RIVAL = Path('edgepulse/serial.zip')
REPEAT = Path('edgepulse/terminal.zip')


def services(z, key):
    records = z.read(key+'/sim.out').split(b'\nM 0\n')[1].split(b'\nZ ',1)[0]
    payload, spans = [], []
    start = None
    for line in records.splitlines():
        if not line.startswith(b'E '):
            continue
        tag,value,t,*_ = map(int,line[2:].split())
        if tag == 3:
            require(start is None,'double start')
            start = (t, value, len(payload))
        elif tag == 8:
            require(start and value==start[1] and len(payload)==start[2]+32 and
                    all(k==2 for k,_ in payload[start[2]:]), 'missing predictions')
            spans.append(t-start[0])
            start = None
        elif tag in (2,4,5):
            payload.append((tag,value))
    require(start is None and tag==7,'unfinished trajectory')
    return payload, spans, t+1+LOAD


def fee(z,key,seed=None):
    steps={p['stage']:p['wall_s'] for p in
           (json.loads(line,parse_float=Fraction) for line in z.read(key+'/events.jsonl').splitlines())}
    if seed is None:
        return HZ*(steps['compiler']+steps['flat'])
    gen=Fraction(json.loads(z.read(key+'/complete.json'))['generate_ns'],10**9)
    return HZ*(gen+sum(steps[s] for s in ('proof','mutant','traffic-build','traffic',
                                         'synth',f'pnr{seed}',f'pack{seed}')))


def alternate(prices, slopes, seed, wired, serial, repeat):
    # Every route needs the same one final wired binary, built at the beginning
    # or end. Keep the terminal chip bill identical too.
    def start(a):
        return fee(a,'serial',seed)+fee(a,'3-fw')
    delta = start(repeat)-start(serial)
    fw_delta = fee(repeat,'fw-wired')-fee(wired,'fw-wired')
    updated = {i:v+fw_delta+(delta if i=='programmable' else 0) for i,v in prices.items()}
    early=sorted(i for i in prices if i.isnumeric())
    A,B='continuous','programmable'
    a,b=updated[A],updated[B]
    require(a<b and updated['none']>a and slopes['none']==slopes[A], 'cold control order')
    cert={}
    for i in early:
        # S >= (1-w)A + wB >= min(A,B) at arbitrary volumes, strictly in
        # the first inequality if the constant term has positive slack.
        weight=max(Fraction(x-z,x-y) for x,y,z in zip(slopes[A],slopes[B],slopes[i],strict=True))
        require(0<=weight<=1 and all(z>=(1-weight)*x+weight*y
                for x,y,z in zip(slopes[A],slopes[B],slopes[i],strict=True)), 'coefficient')
        margin=updated[i]-((1-weight)*a+weight*b)
        require(margin>0,'mixed bound')
        cert[i]=dict(weight=str(weight),margin_s=float(margin/HZ),early_beats_rival=updated[i]<b)
    # The comparison below intentionally gives two prices to the same binary.
    asymmetric=dict(prices)
    asymmetric[B]+=delta+fw_delta
    t=4050
    example={i:float((v+t*slopes[i][1])/HZ) for i,v in asymmetric.items()}
    matched={i:float((v+t*slopes[i][1])/HZ) for i,v in updated.items()}
    return dict(start_change_s=float(delta/HZ),compile_change_s=float(fw_delta/HZ),
                proofs=cert,flips=sum(z['early_beats_rival'] for z in cert.values()),
                batches=[0,t,0],asymmetric_s=example,matched_s=matched)


def study(case,wired,serial,repeat,results,rival):
    outputs,times,ticks = services(serial,'3-'+case)
    require(len(outputs)==158 and len(times)==4 and times==rival['service']
            and ticks==rival['with_load'],'serial work')
    require(services(repeat,'3-'+case)==(outputs,times,ticks),'different repeat')
    masks=[0]+[v for tag,v in outputs if tag==5]
    chips=[f'wired-{m:02x}' for m in masks]
    original,base,cost = services(wired,f'fork-{case}-0-4-wired-00-00')
    require(original==outputs and cost+LOAD==results['continuous']['ticks'],'original work')
    spans={}
    for g in range(4):
        for h in range(g+1):
            part,span,total=services(wired,f'fork-{case}-{g}-1-{chips[h]}-{masks[g]:02x}')
            row=results['windows'][f'{g}/{h}']
            offset=sum(41-i for i in range(g))
            require(outputs[offset:offset+41-g]==part and len(part)==41-g and
                    span==[row['service']] and total==row['ticks'],'changed work')
            spans[g,h]=span[0]
    require(base==[spans[g,0] for g in range(4)],'continuous timing')
    batches={'programmable':times[1:],'continuous':base[1:]}
    for key,p in results['plans'].items():
        batches[key]=[spans[g,max([0]+[i for i in p['builds'] if i<=g])] for g in range(1,4)]
        require(sum(batches[key])==p['intermediate_service'],'intermediate times')
    early=set(results['plans'])-{'none'}
    slopes=[min(batches[k][j] for k in early) - times[j+1] for j in range(3)]
    require(min(slopes)>0,'per-gap domination failed')
    diff=sum(base[1:])-sum(times[1:])
    require(diff>0 and batches['none']==batches['continuous'],'restart cost')

    fw=fee(wired,'fw-wired')
    cases=[]
    for r in results['routes']:
        seed=r['seed']
        prices=[fee(wired,name,seed) for name in chips]
        warm={k:prices[-1]+p['ticks']+sum(prices[i] for i in p['builds'])
              for k,p in results['plans'].items()}
        warm['continuous']=prices[-1]+cost+LOAD
        warm['programmable']=prices[-1]+ticks+fw+LOAD
        fixed=fee(serial,'serial',seed)+fee(serial,'3-fw')
        cold={k:v+(fixed if k=='programmable' else prices[0]+fw) for k,v in warm.items()}
        for key,v in r['totals_s'].items():
            require(abs(float(warm[key]/HZ)-v)<1e-10,'initial total')
        require(abs(float(cold['programmable']/HZ)-
                    r['versus_programmable_cold']['programmable_final_s'])<1e-10,'rival total')
        checks={}
        for start,prices0 in [('warm',warm),('cold',cold)]:
            a=prices0['continuous']
            b=prices0['programmable']
            margin=min(prices0[k] for k in early)-b
            require(margin>0 and prices0['none']>a,'base domination failed')
            first=max(0,ceil((b-a)/diff))
            require((first==0 or a+(first-1)*diff<b) and a+first*diff>=b,'crossover')
            n=r['extra_batches_to_tie_or_beat']['2']
            threshold={key:price+n*sum(batches[key]) for key,price in prices0.items()}
            require(threshold['programmable']==min(threshold.values()) and
                    list(threshold.values()).count(min(threshold.values()))==1,'changed winner')
            checks[start]=dict(totals_s={k:float(v/HZ) for k,v in prices0.items()},
                min_early_minus_programmable_s=float(margin/HZ),
                first_equal_batches_per_gap_for_programmable=first, tie=a+first*diff==b,
                at_previous_threshold=n, programmable_lead_over_2_s=float(
                    (threshold['2']-threshold['programmable'])/HZ))
        checks['repeat']=alternate(cold,batches,seed,wired,serial,repeat)
        cases.append(dict(seed=seed,**checks))
    return dict(service_ticks=batches,minimum_extra_ticks=slopes,layouts=cases)


def collect():
    results=json.loads(LEDGER.read_bytes())['cases']
    checked=serial_run.review(RIVAL)['3']
    with ZipFile(WIRED) as wired, ZipFile(RIVAL) as serial, ZipFile(REPEAT) as repeat:
        for target,z in [('fw-wired/guest.bin',wired),('3-fw/guest.bin',serial),
                         *[(f'serial/route{seed}.bit',serial) for seed in [7,19,41]]]:
            require(repeat.read(target)==z.read(target),'repeat changed '+target)
        cases={k:study(k,wired,serial,repeat,results[k],checked[k]['arms']['0']) for k in LABELS}
    require(sum(a['repeat']['flips'] for s in cases.values() for a in s['layouts'])==9,'flips')
    witness=cases['semeion']['layouts'][2]['repeat']
    require(min(witness['asymmetric_s'],key=witness['asymmetric_s'].get)=='2' and
            min(witness['matched_s'],key=witness['matched_s'].get)=='programmable','sensitivity')
    return dict(cases=cases, hashes={str(p):sha(p) for p in [RIVAL,WIRED,REPEAT,LEDGER,
                Path('flagship/STRESS.md')]})

if __name__=='__main__':
    data=collect()
    if sys.argv[1:]==['--write']:
        save(PATH,data)
    require(sys.argv[1:] in ([],['--write']) and data==json.loads(PATH.read_bytes()),'service drift')
    for k,study0 in data['cases'].items():
        print(k,study0['minimum_extra_ticks'])
        for route in study0['layouts']:
            print(route['seed'],[(t,route[t]['first_equal_batches_per_gap_for_programmable'],
                 route[t]['tie'],round(route[t]['min_early_minus_programmable_s'],6))
                 for t in ['warm','cold']])
