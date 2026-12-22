"""Reassemble the package, including rejected routes and every saved fork."""
import math
import json
from pathlib import Path
import sys

from tools.record import require, sha
from rewire.device import system
from pulse.receipts import collect, digest
from pulse.receipts import include
from zipfile import ZipFile
from pulse.data_model import test
from . import fold, hardware, native, oracle
from .chips import FILES, KINDS, FIXED, LOCK, guard, name
from .run import INPUTS, FW_INPUTS, key_for, memory, dataset, scenario
from .check import verify

ROOT = Path('edgepulse')
BUNDLE = ROOT/'evidence.zip'
NATIVE = ROOT/'host.json'
RESULTS = ROOT/'results.json'
LOAD = 8193
HZ = LOCK['common_mhz']*1000000
SEEDS = LOCK['route_seeds']


# Based on pulse.archive.Archive. Yosys techmap reports its absolute library path.
class Archive:
    """Hash checks detect edits to the published bundle. They cannot prove who ran a tool."""
    def __init__(self, path):
        self.meta, self.data, self.events, self.forks = {}, {}, {}, {}
        with ZipFile(path) as z:
            names = z.namelist()
            require(len(names)==len(set(names)) and sum(i.file_size for i in z.infolist())<160*1024**2,
                    'repeated names or oversize archive')
            for key in names:
                name, file = key.split('/')
                require('/' not in file and name and file,'malformed archive path')
                self.data.setdefault(name,{})[file] = z.read(key)
        for name, files in self.data.items():
            m = self.meta[name] = json.loads(files.pop('complete.json'))
            if 'generate_ns' in m:
                require(type(m['generate_ns']) is int and m['generate_ns']>0,'generation time')
            if 'image.bin' in files or 'state' in files:
                require('image.bin' in files and 'state' in files and len(files['image.bin'])==32768
                        and files['image.bin'][:0x7800] in files['state'],'pre-fork RAM')
            raw = m['files']
            allowed = {k.split('/')[-1] for k in raw if include(k.split('/')[-1],False)}
            require(files.keys()==allowed==m['included'].keys(),'incomplete stage '+name)
            for key, data in files.items():
                require(digest(data)==m['included'][key],'file hash '+key)
                original = raw[m['attempt']+'/'+key]
                if key in m['normalized']:
                    require(b'/Users/' not in data and b'/home/' not in data and b'/private/' not in data and
                            b'./.local/oss-cad-suite/' in data, 'unexpected normalization')
                    require(key in {'route7.json','route19.json','route41.json','proof.out','mutant.out'},
                            'unexpected redaction')
                else:
                    require(digest(data)==original,'original file hash '+key)
            commands = self.events[name] = {}
            for line in files.get('events.jsonl',b'').splitlines():
                event = json.loads(line)
                k = event['stage']
                require(k not in commands and event['exit']==0 and not event.get('timeout')
                        and math.isfinite(event['wall_s']) and 0<event['wall_s']<=event['timeout_s']+1
                        and event['peak_rss_bytes']>0 and event['command'], 'command failed '+k)
                require(raw[m['attempt']+'/'+k+'.out']==event['stdout_sha'],'stdout hash '+k)
                commands[k] = event

    def steps(self,name,expected):
        require(list(self.events[name])==expected,'command sequence '+name)

    def raw_hash(self,name,key):
        m=self.meta[name]
        return m['files'][m['attempt']+'/'+key]


def files(paths):
    return {p:sha(p) for p in paths}


def routes(a,key,m):
    f = a.data[key]
    require(type(m['generate_ns']) is int and m['generate_ns']>0,'generation time')
    require(m['net']==a.raw_hash(key,'net.json') and len(m['routes'])==len(SEEDS),'missing net or route')
    for seed,item in zip(SEEDS,m['routes'],strict=True):
        raw = json.loads(f[f'route{seed}.json'])
        clock, = raw['fmax'].values()
        counts = {k:v['used'] for k,v in raw['utilization'].items()}
        bit = f[f'route{seed}.bit']
        require(clock['constraint']==LOCK['common_mhz'] and item==dict(seed=seed,bit=digest(bit),
                bytes=len(bit),mhz=clock['achieved'],**counts),'placement metadata')
        cmd = a.events[key][f'pnr{seed}']['command']
        require(cmd[:12]==['nextpnr-ecp5','--25k','--package','CABGA381','--speed','6',
                '--freq','25','--seed',str(seed),'--threads','1'],'placement command')
    require(m['fit']==all(x['mhz']>=LOCK['common_mhz'] and all(
        x[k]<=v for k,v in LOCK['cap'].items()) for x in m['routes']),'eligibility')


def circuit(a,key):
    m,f = a.meta[key],a.data[key]
    kind,mask = m['kind'],m['mask']
    require(key==name(kind,mask) and m['sources']==dict(files=files(FILES),kind=kind,
            mask=mask,seeds=SEEDS),'hardware source')
    gen = hardware if kind in KINDS[:3] else fold
    require(f['system.v']==system().encode() and f['extension.v']==gen.rtl(kind,mask).encode()
            and digest(f['extension.v'])==m['rtl'] and f['contract.v']==gen.contract(kind,mask).encode()
            and f['fault.v']!=f['extension.v'],'circuit or contract changed')
    expected = ['proof','mutant','traffic-build','traffic','synth']
    expected += [f'{op}{seed}' for seed in SEEDS for op in ('pnr','pack')]
    if m['fit']:
        expected.append('simulator')
        require(f['debug.v']==system(True).encode(),'debug model')
    a.steps(key,expected)
    require(b'SAT proof finished - no model found: SUCCESS!' in f['proof.out']
            and b'SAT proof finished - model found: FAIL!' in f['mutant.out']
            and json.loads(f['witness.json'])['signal'] and b'WITNESS' in f['traffic.out'],'proof or fault')
    routes(a,key,m)
    times = {k:v['wall_s'] for k,v in a.events[key].items()}
    times['generation'] = m['generate_ns']/1e9
    common = sum(times[k] for k in ('generation','proof','mutant','traffic-build','traffic','synth'))
    costs = [common+times['pnr'+str(s)]+times['pack'+str(s)] for s in SEEDS]
    return dict(kind=kind,mask=mask,fit=m['fit'],cost_s=costs,parts_s=times,
                all_seeds_s=sum(costs)-2*common,routes=m['routes'])


def validate_fork(a,key):
    f,m = a.data[key],a.meta[key]
    p = m['params']
    data,g,span,kind,physical,start = (p[v] for v in ('data','g','span','kind','physical','start'))
    chip = name(kind,physical)
    require(key==key_for(data,g,span,kind,physical,start) and a.meta[chip]['fit'],'wrong branch')
    code = a.data['fw-'+kind]['guest.bin']
    c,w,s = scenario(data,g,span)
    image,end = memory(code,physical,start,w,s,c)
    seed = LOCK['arm_seed']+('optical','semeion','zero').index(data)*10000+g*100+physical+KINDS.index(kind)
    a.steps(key,['sim'])
    cmd = a.events[key]['sim']['command']
    require(image==f['image.bin'] and image[:0x7800] in f['state'] and seed==p['seed']
            and m['sources']==dict(params=p,processor=a.raw_hash(chip,'obj/Vsystem'),
                                    binary=digest(code),files=files(INPUTS))
            and cmd[0].endswith('/'+chip+'/'+a.meta[chip]['attempt']+'/obj/Vsystem')
            and cmd[3:]==list(map(str,(seed,LOCK['limit_cycles'],end,p['arms']))),'image or command')
    data = verify(f['sim.out'].decode(),code,kind,physical,start,w,s,c,p['arms'])
    require(all(m[k]==v for k,v in data.items()),'transcript disagrees')
    return data


def replay(path=BUNDLE):
    guard()
    a = Archive(path)
    boards,fw,forks = {},{},{}
    for key,m in a.meta.items():
        if key.startswith('fw-'):
            a.steps(key,['compiler','flat'])
            kind = key[3:]
            require(m['sources']==dict(files=files(FW_INPUTS),kind=kind,code=KINDS.index(kind))
                    and m['binary']==digest(a.data[key]['guest.bin']),'firmware')
            fw[kind] = sum(v['wall_s'] for v in a.events[key].values())
        elif key.startswith('fork-'):
            forks[key] = validate_fork(a,key)
        else:
            boards[key] = circuit(a,key)
    expected = {'wired'} | {kind for kind in FIXED if boards[name(kind,0)]['fit']}
    require(set(fw)==expected,'missing firmware')
    return boards,fw,forks,dict(commands=sum(map(len,a.events.values())),
        peak_job_bytes=max(e['peak_rss_bytes'] for g in a.events.values() for e in g.values()),
        host_job_s=sum(e['wall_s'] for g in a.events.values() for e in g.values()),
        simulator_s=sum(e['wall_s'] for g in a.events.values() for k,e in g.items() if k in ('sim','simulator')),
        forks=len(forks),boards=len(boards),bitstreams=len(boards)*len(SEEDS))


def total(entry,arm='0'):
    return LOAD+entry['prefix']+entry['arms'][arm]['cycles']


def summary(boards,fw,forks,data,host,used):
    history = [0]
    steps = []
    def record(g,k,phys,start,span=1):
        key = key_for(data,g,span,k,phys,start)
        used.add(key)
        return forks[key]
    for g in range(4):
        mask = history[-1]
        case = record(g,'wired',mask,mask)
        require(case['stages'][0]['after']==case['choice'],'decision')
        steps.append(case)
        history.append(case['choice'])
    g4 = record(4,'wired',history[4],history[4])
    common = [case['stages'][0] for case in steps]
    m = [boards[name('wired',h)] for h in history]
    require(all(b['fit'] for b in m),'wired cap')
    def timed(case,arm='0'):
        return case['arms'][arm]['times'][0]
    marginals = []
    for g in range(1,4):
        start = history[g]
        def search(h):
            case = record(g,'wired',history[h],start)
            require(case['stages']==[common[g]],'retained divergence')
            return timed(case)['search']
        first = search(1)
        old = search(0)
        prev = search(g-1)
        now = search(g)
        require(timed(steps[g],'2')['search']==old,'generic timing mismatch')
        setup = m[g]['cost_s'][0]
        delta = prev-now
        marginals.append(dict(g=g,base=old,g1=first,previous=prev,current=now,delta=delta,
                              saved_s=delta/HZ,setup_s=setup,net_s=delta/HZ-setup,
                              repeat_search_minimum=math.ceil(setup*HZ/delta) if delta>0 else None))
    # Equal horizon includes four service windows, four choices and a ready G4.
    # Each new static board must reload memory. The final service is diagnostic.
    count = sum(total(x) for x in steps)+LOAD
    new_cost = [sum(b['cost_s'][i] for b in m[1:]) for i in range(len(SEEDS))]
    wire_times = [sum(total(steps[g])/(m[g]['routes'][i]['mhz']*1e6) for g in range(4))
                  + LOAD/(m[4]['routes'][i]['mhz']*1e6) for i in range(len(SEEDS))]
    transfer = sum(b['routes'][0]['bytes'] for b in m[1:])
    after = new_cost[0]+count/HZ
    rebuilt = dict(cycles=count,guest_s=count/HZ,build_s=new_cost,after_start_s=after,
                   cold_s=after+fw['wired']+m[0]['cost_s'][0],routed_guest_s=wire_times,
                   after_all_routes_s=count/HZ+sum(b['all_seeds_s'] for b in m[1:]),
                   bytes=transfer,transfer_s_at_MBps={str(v):transfer/(v*1e6) for v in (1,10,100)},
                   service4=timed(g4)['service'],search=[timed(s)['search'] for s in steps],
                   software=[timed(s,'1')['search'] for s in steps],
                   ops=[timed(s)['search_ops'] for s in steps])
    fixed = {}
    for k in sorted(fw):
        board = boards[name(k,0)]
        continuous = record(0,k,0,0,4)
        terminal = record(4,k,0,history[4])
        require(continuous['stages']==common and terminal['stages']==g4['stages'],'fixed divergence')
        for arm in (('0','1','2') if k=='wired' else ('0','1')):
            n = total(continuous,arm)
            methods = continuous['arms'][arm]['times']
            key = k+{'0':'','1':'-sw','2':'-generic'}[arm]
            fixed[key] = dict(cycles=n,after_start_s=n/HZ,service4=timed(terminal,arm)['service'],
                              cold_s=n/HZ+fw[k]+board['cost_s'][0],
                              search=[s['search'] for s in methods],
                              ops=[s['search_ops'] for s in methods],
                              routed_guest_s=[n/(r['mhz']*1e6) for r in board['routes']])
    best = min(fixed,key=lambda k:fixed[k]['cycles'])
    rival = fixed[best]['after_start_s']
    gates = dict(paid=any(left['net_s']>0 and right['net_s']>0 for left,right in
                          zip(marginals,marginals[1:])),faster=after<=0.95*rival)
    out = dict(history=history,stages=common,marginals=marginals,rebuilt=rebuilt,fixed=fixed,
               fastest_fixed=best,gates=gates,
               # Would eliminating ALL guest work be enough? Even just one packing step?
               free_guest_deficit_s=new_cost[0]-rival,
               pack_only_deficit_s=sum(x['parts_s']['pack7'] for x in m[1:])-rival,
               difference_s=after-rival)
    if data!='zero':
        c,w,s,v = dataset(data)
        score = oracle.quality(w,v if data=='optical' else None,
                               test() if data=='optical' else v,c,history)
        last = score['stages'][-1]
        for key in ('validation','test'):
            item = last[key]
            if item is not None:
                gates[key] = item['correct']>item['baseline_correct'] and 100*(
                    item['fixed_correct']-item['correct'])<=item['n']*LOCK['max_loss_pp']
        h = host[data]
        require(h['trace']['masks']==history[1:],'host divergence')
        out.update(quality=score,native_s=h['median_s'])
    return out


def compute(path=BUNDLE,host_file=NATIVE):
    boards,fw,forks,work = replay(path)
    host = json.loads(host_file.read_bytes())
    native.check(host)
    used = set()
    data = {k:summary(boards,fw,forks,k,host,used) for k in ('optical','semeion','zero')}
    require(used==set(forks),'unexpected forks')
    require(set(boards)=={name('wired',mask) for d in data.values() for mask in d['history']}|
            {name(k,0) for k in FIXED},'unexpected boards')
    return dict(bundle=sha(path),host=sha(host_file),protocol=sha(ROOT/'lock.json'),
                workload=work,boards=boards,firmware_s=fw,data=data,
                passed=all(all(data[k]['gates'].values()) for k in ('optical','semeion')))


def display(obj):
    print(obj['workload'])
    for k,d in obj['data'].items():
        print(k,d['history'],'marginal cycles',[v['delta'] for v in d['marginals']])
        print('  elapsed s',d['rebuilt']['after_start_s'],'vs',d['fastest_fixed'],
              d['fixed'][d['fastest_fixed']]['after_start_s'],d['gates'])
        if 'quality' in d:
            print('  evaluation [guest, pooled, base]',
                  [(v['test']['correct'],v['test']['fixed_correct'],v['test']['baseline_correct'])
                   for v in d['quality']['stages']])
    print('Paid compounding gate:',obj['passed'])


if __name__=='__main__':
    from tools.record import save
    if len(sys.argv)>1:
        root,output,host_file = map(Path,sys.argv[1:])
        output.mkdir(exist_ok=False,parents=True)
        pack = output/'evidence.zip'
        collect(root,root/'_unused',pack)
        obj = compute(pack,host_file)
        save(output/'results.json',obj)
    else:
        obj = compute()
        require(json.loads(RESULTS.read_bytes())==obj,'derived table changed')
    display(obj)
