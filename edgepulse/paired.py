"""Gemini's packing challenge, exploratory. Reuse the original wired simulators.

. tools/env.sh
python3 -B -m edgepulse.paired run runs/edge-paired-v2 runs/edge-v1
python3 -B -m edgepulse.paired pack runs/edge-paired-v2 runs/edge-paired.zip
python3 -B -m edgepulse.paired replay runs/edge-paired.zip edgepulse/evidence.zip

Replay also accepts runs/edge-v1 in place of the original evidence archive.
The two firmware builds have distinct checkpoints. Each restores its own
checkpoint for all four arms, using the original order, masks and images.
No synthesis, routing, host decisions or held-out scoring in this experiment.
Total cycles include 8193 for RAM load, boot to checkpoint and the selected
arm. Every window restarts. A positive saving means fewer cycles or calls.
Comparisons include loop specialization, code layout and register allocation.
Watch zero- and one-missing-layer controls, where call counts cannot change.
"""
from functools import lru_cache
import json
from pathlib import Path
import sys
from types import FunctionType

from pulse.receipts import collect, digest
from shared.stage import stage
from tools.record import require, sha
from . import check
from .audit import Archive
from .chips import LOCK, guard, name
from .run import INPUTS, FW_INPUTS, key_for, memory, scenario

DATA = ('optical', 'semeion', 'zero')
ARM = '0124'
FW = 'fw-wired'
FILE = 'edgepulse/paired.py'
ORIGINAL = '6ed122a8a646ee4b8878dd53950bdc7294b8c033a8f1367d7480151a65756078'
FLAGS = ['zig','cc','-target','riscv32-freestanding','-mcpu=generic_rv32','-mabi=ilp32',
         '-ffreestanding','-nostdlib','-fno-stack-protector','-O3','-mno-relax',
         '-fomit-frame-pointer','-g0','-Wl,-T,src/link.ld','-DKIND=0','src/start.S']


def derived():
    """Specialize only the missing-layer loop for one G0–G3 window."""
    source = Path('edgepulse/guest.c').read_bytes()
    require(digest(source)==ORIGINAL, 'wrong original guest')
    text = source.decode()
    before = """                    for(U h=0;h<m;h++){
                        U k=missing[h];
                        total+=soft ? difference(point[k],encoded[c][k],method):e[k];
                    }"""
    after = """                    if(method==1){
""" + before + """
                    }else if(m){
                        U first=missing[0];
                        U lo=point[first]^encoded[c][first];
                        if(m==1)total+=op2(lo,0);
                        else{
                            U second=missing[1];
                            total+=op2(lo,point[second]^encoded[c][second]);
                            if(m==3){
                                U last=missing[2];
                                total+=op2(point[last]^encoded[c][last],0);
                            }
                        }
                    }"""
    part = '        for(U part=0;part<2;part++){'
    require(text.count(before)==text.count(part)==1, 'unexpected guest loop')
    return text.replace(before,after).replace(part,'        if(m>3){io[7]=7;return;}\n'+part).encode()


def hashes(paths):
    return {p:sha(p) for p in paths}


def build_inputs():
    return dict(files=hashes(FW_INPUTS+[FILE]), derived=digest(derived()), flags=FLAGS)


def compile_guest(r):
    source,elf,code = (r.d/f for f in ('paired.c','guest.elf','guest.bin'))
    source.write_bytes(derived())
    r.call('compiler',*FLAGS,source,'-o',elf)
    r.call('flat','python3','-B','tools/flat.py',elf,code)
    require(0<code.stat().st_size<0x4800,'code overflow')
    return dict(binary=sha(code))


@lru_cache(maxsize=20000)
def features(d):
    # Direct bit indices, independent of the guest's shifts and masks.
    return tuple(sum((((d>>i) ^ (d>>(32+(i^k)))) & 1)<<i for i in range(32)) for k in range(8))


def paired_calls(kind,arm,physical,mask,design,rows,centers):
    require(kind=='wired' and arm in (0,1,2,4) and physical&mask==physical
            and 0<=mask<256 and mask.bit_count()<=3,'unsupported packing case')
    if arm in (1,4):
        return
    hard = physical if arm==0 else 0
    missing = [k for k in range(8) if ((mask ^ hard)>>k)&1]
    rest = [k for k in range(8) if not (mask>>k)&1] if design else []
    for x,_ in rows:
        for center in centers:
            d = x^center
            if arm==0:
                yield from check.custom(kind,d,hard,design)
            else:
                yield 2,d,d.bit_count()
            f = features(d)
            for pos in range(0,len(missing),2):
                word = sum(f[k]<<(32*i) for i,k in enumerate(missing[pos:pos+2]))
                yield 2,word,word.bit_count()
            for k in rest:
                yield 2,f[k],f[k].bit_count()


# The stock verifier checks events, deadlines, sham, opcode and retirement.
# Replace only its PCPI operand oracle in a private namespace.
verify = FunctionType(check.verify.__code__, dict(vars(check),calls_for=paired_calls))


def raw(meta,filename):
    return meta['files'][meta['attempt']+'/'+filename]


def reference(path):
    """Return a reader for the original traces, either local or published."""
    if path.is_dir():
        def read(key,filename=None):
            m = json.loads((path/key/'complete.json').read_bytes())
            if filename is None:
                return m
            blob = (path/key/m['attempt']/filename).read_bytes()
            require(raw(m,filename)==digest(blob), 'original evidence changed')
            return blob
        return read
    base = Archive(path)
    return lambda key,filename=None: base.meta[key] if filename is None else base.data[key][filename]


def cases(read):
    """Derive retained processors exclusively from the original guest choices."""
    for data in DATA:
        history = [0]
        for g in range(4):
            start = history[-1]
            for j,physical in enumerate(history):
                key = key_for(data,g,1,'wired',physical,start)
                original = read(key)
                params = dict(kind='wired',physical=physical,start=start,data=data,g=g,span=1,
                              arms=ARM,seed=LOCK['arm_seed']+DATA.index(data)*10000+g*100+physical)
                board = read(name('wired',physical))
                require(board['fit'] and board['kind']=='wired' and board['mask']==physical
                        and original['params']==params and original['sources']==dict(
                            params=params,processor=raw(board,'obj/Vsystem'),
                            binary=read(FW)['binary'],files=hashes(INPUTS)), 'original inputs')
                if j==0:
                    nxt = original['choice']
                require(original['choice']==nxt and nxt&start==start and nxt.bit_count()==g+1,
                        'original history disagrees')
                yield key,j,original,board
            history.append(nxt)


def inputs(old,code):
    return dict(files=hashes(INPUTS+[FILE]),params=old['params'],binary=digest(code),
                processor=old['sources']['processor'],original_binary=old['sources']['binary'],
                original_trace=raw(old,'sim.out'),original_checkpoint=raw(old,'state'))


def compare(old,new):
    p = old['params']
    require(all(old[k]==new[k] for k in ('order','choice','stages','params')), 'work or order drift')
    costs = {}
    for arm in ARM:
        missing = (p['start'] ^ (p['physical'] if arm=='0' else 0)).bit_count()
        saved_pairs = missing//2 if arm in '02' else 0
        a,b = old['arms'][arm],new['arms'][arm]
        before,after = a['times'][0],b['times'][0]
        require(a['custom']-b['custom']==1600*saved_pairs
                and before['search_ops']-after['search_ops']==1280*saved_pairs,'packing exposure')
        def cost(item,stats,times):
            return dict(total=8193+item['prefix']+stats['cycles'],search=times['search'],
                        service=times['service'],calls=stats['custom'],search_calls=times['search_ops'])
        first,second = cost(old,a,before),cost(new,b,after)
        costs[arm] = dict(original=first,paired=second,saved={k:first[k]-second[k] for k in first})
    return costs


def summarize(rows):
    """Four distinct single-window runs per policy, never a continuous run."""
    out = {}
    for data in DATA:
        trials = {(v['stage'],v['resident']):v['arms'] for v in rows.values() if v['data']==data}
        policies = {'fresh':('0',[0,1,2,3]), 'keep_g0':('0',[0,0,0,0]),
                    'keep_g1':('0',[0,1,1,1]), 'previous':('0',[0,0,1,2]),
                    'generic':('2',[0,1,2,3]), 'disabled':('1',[0,1,2,3])}
        outcomes = {}
        for policy,(arm,indices) in policies.items():
            runs = [trials[g,j][arm] for g,j in enumerate(indices)]
            outcomes[policy] = {v:{k:sum(t[v][k] for t in runs) for k in runs[0][v]}
                                for v in ('original','paired','saved')}
        for build in ('original','paired'):
            outcomes[build+'_previous_minus_fresh_search'] = [
                trials[g,g-1]['0'][build]['search'] - trials[g,g]['0'][build]['search']
                for g in (1,2,3)]
        out[data] = outcomes
    return out


def run(root,base):
    guard()
    read = reference(base)
    info = stage(root,FW,compile_guest,build_inputs())
    code = (root/FW/info['attempt']/'guest.bin').read_bytes()
    for key,j,old,board in cases(read):
        p = old['params']
        exe = base/name('wired',p['physical'])/board['attempt']/'obj/Vsystem'
        require(sha(exe)==old['sources']['processor'],'processor changed')
        centers,w,s = scenario(p['data'],p['g'],1)
        def attempt(r):
            img,end = memory(code,p['physical'],p['start'],w,s,centers)
            (r.d/'image.bin').write_bytes(img)
            text = r.call('sim',exe,r.d/'image.bin',r.d/'state',p['seed'],LOCK['limit_cycles'],end,ARM,
                          timeout=150)
            result = verify(text,code,'wired',p['physical'],p['start'],w,s,centers,ARM)
            return dict(params=p,**result)
        new = stage(root,key,attempt,inputs(old,code))
        costs = compare(old,new)
        print(key,'resident generation',j,'saved cycles',costs['0']['saved']['total'],
              'generic',costs['2']['saved']['total'],flush=True)


def replay(bundle,base):
    """Verify both full trace sets before reporting any cycle differences."""
    guard()
    a,read = Archive(bundle),reference(base)
    a.steps(FW,['compiler','flat'])
    meta = a.meta[FW]
    code = a.data[FW]['guest.bin']
    original_code = read(FW,'guest.bin')
    args = a.events[FW]['compiler']['command']
    require(meta['sources']==build_inputs() and meta['binary']==digest(code)
            and digest(derived())==a.raw_hash(FW,'paired.c') and args[:-3]==FLAGS
            and args[-3].endswith('/paired.c') and args[-2]=='-o' and args[-1].endswith('/guest.elf')
            and a.events[FW]['flat']['command']==['python3','-B','tools/flat.py',args[-1],
                                                   str(Path(args[-1]).with_name('guest.bin'))]
            and read(FW)['binary']==digest(original_code)!=digest(code),'firmware identity')
    rows = {}
    for key,j,old,board in cases(read):
        a.steps(key,['sim'])
        p,m,f = old['params'],a.meta[key],a.data[key]
        centers,w,s = scenario(p['data'],p['g'],1)
        spec = ('wired',p['physical'],p['start'],w,s,centers,ARM)
        old_result = check.verify(read(key,'sim.out').decode(),original_code,*spec)
        img,end = memory(code,p['physical'],p['start'],w,s,centers)
        cmd = a.events[key]['sim']['command']
        require(old['params']==m['params'] and m['sources']==inputs(old,code)
                and img==f['image.bin'] and len(f['state'])>=len(img)
                and memory(original_code,p['physical'],p['start'],w,s,centers)[0]==read(key,'image.bin')
                and len(read(key,'state'))>=len(img) and raw(old,'state')!=digest(f['state'])
                and cmd[0].endswith('/'+name('wired',p['physical'])+'/'+board['attempt']+'/obj/Vsystem')
                and cmd[1].endswith('/'+key+'/'+m['attempt']+'/image.bin')
                and cmd[2]==str(Path(cmd[1]).with_name('state'))
                and cmd[3:]==list(map(str,[p['seed'],LOCK['limit_cycles'],end,ARM])),'image or command')
        new_result = verify(f['sim.out'].decode(),code,*spec)
        require(all(old[k]==v for k,v in old_result.items()) and all(m[k]==v for k,v in new_result.items()),
                'trace counters or work changed')
        rows[key] = dict(data=p['data'],stage=p['g'],resident=j,arms=compare(old,m),
                         trace=digest(f['sim.out']),original_trace=raw(old,'sim.out'),
                         work=digest(json.dumps(m['stages'],sort_keys=True).encode()))
    require(set(a.meta)=={FW,*rows} and len(rows)==30,'branch coverage')
    events = [e for group in a.events.values() for e in group.values()]
    return dict(rows=rows,summary=summarize(rows),binary=digest(code),original_binary=digest(original_code),
                host_seconds=sum(e['wall_s'] for e in events),
                max_job_bytes=max(e['peak_rss_bytes'] for e in events),
                load_cycles=8193,arms={'0':'resident','1':'disabled','2':'generic','4':'sham'})


if __name__=='__main__':
    operation,first,second = sys.argv[1:]
    root,other = Path(first),Path(second)
    if operation=='run':
        run(root,other)
    elif operation=='pack':
        collect(root,root/'unused',other)
        print(sha(other),other,other.stat().st_size,'bytes')
    elif operation=='replay':
        print(json.dumps(replay(root,other),sort_keys=True,indent=2))
    else:
        raise ValueError(__doc__)
