"""Validate recorded tool outputs and reconstruct every branch without a simulator."""
from hashlib import sha256
import json
import math
from pathlib import Path
import re
from statistics import median
from zipfile import ZipFile
from rewire.device import system
from tools.record import require, sha
from . import hardware, native, fixed, support
from .build import guard, sources, image, LOCK, FULL
from .check import verify
from .compiler import network
from .data_model import model, test
from .oracle import predict, predictions
from .receipts import digest, include
from .split import partition
from .standalone import pins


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
            raw = m['files']
            allowed = {k.split('/')[-1] for k in raw if include(k.split('/')[-1],name in ('direct','reduced'))}
            require(files.keys()==allowed==m['included'].keys(),'incomplete stage '+name)
            for key, data in files.items():
                require(digest(data)==m['included'][key],'file hash '+key)
                original = raw[m['attempt']+'/'+key]
                if key in m['normalized']:
                    require(key in {'route7.json','route19.json','route41.json','net.json','events.jsonl'},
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

    def circuit(self,name,mask,centers,rows,cert):
        f,m = self.data[name],self.meta[name]
        seeds = LOCK['route_seeds']
        dedicated = name in ('direct','reduced')
        expected = ['compile','vectors','synth'] if dedicated else [
            'proof','mutant','traffic-build','traffic','synth']
        for seed in seeds:
            expected.append('pnr'+str(seed))
            if not dedicated:
                expected.append('pack'+str(seed))
        self.steps(name,expected if dedicated else expected+['simulator'])
        require(m['net']==self.raw_hash(name,'net.json') and m['sources']['seeds']==seeds
                and m['sources']['mask']==mask,'build identity')
        if dedicated:
            require(m['keep']==mask and m['rtl']==digest(f['classifier.v'])
                    and f['classifier.v']==network(centers,mask).encode() and f['pins.lpf']==pins().encode(),
                    'classifier mismatch')
            vectors = [(x,predict(x,centers,FULL)) for x,_ in rows]
            for w in cert['witnesses']:
                vectors.extend([(w['x'],w['class_x']), (w['y'],w['class_y'])])
            require(f['rows.hex']==''.join(f'{y:x}{x:016x}\n' for x,y in vectors).encode()
                    and m['checks']==len(vectors) and f['vectors.out'].split()[:2]==[
                        b'PASS',str(len(vectors)).encode()], 'standalone vectors')
        else:
            require(m['sources']==dict(sources(),mask=mask,seeds=seeds),'hardware inputs changed')
            require(m['rtl']==digest(f['extension.v']) and f['extension.v']==hardware.rtl(mask).encode()
                    and f['contract.v']==hardware.contract(mask).encode() and f['system.v']==system().encode()
                    and f['debug.v']==system(True).encode(), 'hardware mismatch')
            require(b'SAT proof finished - no model found: SUCCESS!' in f['proof.out']
                    and b'SAT proof finished - model found: FAIL!' in f['mutant.out']
                    and f['fault.v']!=f['extension.v'], 'proof polarity')
            count = len(f['traffic.hex'].splitlines())
            result = re.match(rb'WITNESS index=(\d+) want=(\d+) mutant=(\d+)\nPASS (\d+) transactions',f['traffic.out'])
            require(result and int(result[4])==count and count>640, 'traffic replay')
            i, good, bad = map(int,result.groups()[:3])
            require(good!=bad and int(f['traffic.hex'].splitlines()[i],16)&0xffffffff==good,
                    'mutation mismatch')
            signals = {s['name']:[d for d in s.get('data',[]) if d]
                       for s in json.loads(f['witness.json'])['signal']}
            require(int(signals['reference'][-1],2)==good and int(signals['z'][-1],2)==bad,'solver replay')
            require(m['fit'] and 0<m['generate_ns']<10**10,'missing build bill')
        for seed,route in zip(seeds,m['routes'],strict=True):
            event = self.events[name]['pnr'+str(seed)]
            args = event['command']
            require('--25k' in args and all(args[args.index('--'+k)+1]==v for k,v in
                [('seed',str(seed)),('package','CABGA381'),('speed','6'),('freq','25'),('threads','1')]),
                'route flags')
            r = json.loads(f[f'route{seed}.json'])
            clock, = r['fmax'].values()
            expected = {k:v['used'] for k,v in r['utilization'].items()}
            require(clock['constraint']==LOCK['common_mhz']<=clock['achieved'] and
                    all(0<=expected[k]<=cap for k,cap in LOCK['cap'].items()), 'cap or clock')
            expected.update(seed=seed,mhz=clock['achieved'])
            if not dedicated:
                bit = f[f'route{seed}.bit']
                expected.update(bit=digest(bit),bytes=len(bit))
            require(route==expected,'route report disagreement')
        require(len({v['TRELLIS_COMB'] for v in m['routes']})==1, 'placement-dependent cells')

    def replay(self):
        guard()
        w,s,_ = partition()
        centers,rows = model(),test()
        self.steps('fw',['compiler','flat'])
        fw = self.data['fw']['guest.bin']
        require(self.meta['fw']['sources']==sources() and digest(fw)==self.meta['fw']['binary'],'firmware identity')
        cert = support.certificate(centers)
        require(json.loads(Path('pulse/support.json').read_bytes())==cert,'certificate changed')
        exact = cert['mask']

        def fork(name,physical,start,windows,services,arms):
            f,m = self.data[name],self.meta[name]
            self.steps(name,['sim'])
            persist = name.startswith('persistent')
            ram,end = image(fw,None if persist else physical,start,windows,services,centers)
            seed = 131 if persist else int(sha256(name.encode()).hexdigest()[:8],16)
            call = self.events[name]['sim']['command']
            chip = 'live' if physical is None else f'fixed-{physical:016x}'
            require(m['sources']['exe']==self.raw_hash(chip,'obj/Vsystem') and '/'+chip+'/' in call[0]
                    and call[3:]==list(map(str,[seed,LOCK['limit_cycles'],end,arms])),'wrong simulator')
            require(ram==f['image.bin'] and len(f['state'])>=len(ram) and m['sources']['physical']==physical
                    and (persist or m['state']==digest(f['state'])),'checkpoint or data mismatch')
            spec = (fw,physical,start,windows,services,centers,arms,LOCK['limit_cycles'])
            result = verify(f['sim.out'].decode(),*spec)
            require(all(m[k]==v for k,v in result.items()),'transcript disagrees '+name)
            self.forks[name]=result
            if name=='live0':
                challenge(f['sim.out'].decode(),spec)
            return result['stages']

        chain = fork('chain',None,FULL,w,s,'012345')
        masks = [FULL]+[e['next'] for e in chain]
        for i,entry in enumerate(chain):
            for label,physical in [('static',masks[i]),('live',None)]:
                got = fork(label+str(i),physical,masks[i],w[i:i+1],s[i:i+1],'012345')
                require(got==[entry], 'fork drift')
        for i in (0,1):
            got = fork('persistent'+str(i),masks[i],masks[i],w[i:],s[i:],'25')
            require(got==chain[i:], 'persistent drift')
        final = masks[-1]
        for label,physical,start in [('deployed',None,final),('compiled',final,final),
                                     ('unpruned',FULL,FULL),('exact',exact,exact),('writeexact',None,exact)]:
            for i in range(0,len(rows),512):
                fork(label+str(i//512),physical,start,[[]],[rows[i:i+512]],'012')
        circuits = {'live':None, 'direct':FULL, 'reduced':exact}
        circuits.update({f'fixed-{x:016x}':x for x in masks+[exact]})
        require(set(self.meta)==set(circuits)|set(self.forks)|{'fw','native','controls'},'archive coverage')
        for key,mask in circuits.items():
            self.circuit(key,mask,centers,rows,cert)
        self.steps('controls',[])
        ctl,pool = self.meta['controls'],sum(w,[])
        require(ctl['opt']==fixed.select(pool,centers) and ctl['greedy']==fixed.greedy(pool,centers)
                and ctl['opt_ns']>0, 'one-shot mismatch')
        for choice,score in ctl['opt']['scores']:
            computed = predictions(pool,centers,choice)
            require(score==sum(y==v for (_,y),v in zip(pool,computed,strict=True)),'fixed scores')
        self.steps('native',['native-build','native-time'])
        meta = self.meta['native']
        raw = json.loads(self.data['native']['native-time.out'])
        require(native._input(centers,w,s)==self.data['native']['native.bin']
                and meta['source_sha256']==sha('pulse/native.c') and raw['reps']==64, 'native mismatch')
        native._check(raw,centers,w,s)
        for name,batch in raw['methods'].items():
            require(len(batch)==15 and min(batch)>0 and batch==meta['methods'][name]['batch_ns']
                    and median(batch)/64/1e9==meta['methods'][name]['median_s'], 'native timing')
        require(meta['methods'].keys()==raw['methods'].keys() and
                meta['median_s']==min(r['median_s'] for r in meta['methods'].values()), 'native selection')
        return masks,exact


def challenge(text,spec):
    """These are copies of the live trace. Change one thing per trial."""
    lines = text.splitlines()
    for tag,field,delta in [('E 4 ',2,1),('E 5 ',2,1),('E 2 ',3,-10000000),
                            ('R ',2,1),('R ',5,1),('R ',7,1),('Z ',7,1)]:
        mutated = list(lines)
        i = next(i for i,line in enumerate(lines) if line.startswith(tag))
        row = lines[i].split()
        row[field] = str(int(row[field])+delta)
        mutated[i] = ' '.join(row)
        try:
            verify('\n'.join(mutated),*spec)
        except ValueError:
            continue
        raise ValueError('negative control survived '+str((tag,field,delta)))
