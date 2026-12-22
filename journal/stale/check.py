"""Check matching across archives directly from the stored RAM and marker lines.

Run the three semantic replays separately. This additional check does not
import their decoders, oracle, interval or price functions.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from struct import pack,unpack_from
from zipfile import ZipFile

ROOT = Path('journal')
OFFSET = {1:23423, 2:35775, 3:51039}


def need(condition,reason):
    if not condition:
        raise ValueError(reason)


def reject(f,*args):
    try:
        f(*args)
    except ValueError as error:
        print('rejected',error)
    else:
        raise RuntimeError('mutation accepted')


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def read(z,label,fw,logical,physical,grid,rate):
    state = z.read(label+'/state')
    need(state.count(fw)==1,'firmware image')
    pos = state.index(fw)+0x4800
    need(unpack_from('<6I',state,pos)==(physical,1,32,128,logical,2),'prefix or job shape')
    need(state[pos+104:pos+360]==grid,'different drawing order')
    # The archived trace keeps all MMIO events verbatim, even in its compact form.
    lines = z.read(label+'/trace').splitlines()
    starts = [int(r.split()[3]) for r in lines if r.startswith(b'E 3 ')]
    need(len(starts)==2 and starts[1]-starts[0]==rate,'different marker interval')
    answers = {tag:[int(r.split()[2]) for r in lines if r.startswith(b'E %d '%tag)]
               for tag in (2,4,5)}
    need(len(answers[2])==64 and answers[2][:32]==answers[2][32:],'different predictions')
    return state[pos+4:pos+360+128*12],answers


def check():
    def data(folder):
        return json.loads((ROOT/folder/'results.json').read_bytes())
    old,more,last = map(data,('device','diverse','stale'))
    need(all(sha(ROOT/'device'/k)==v for k,v in more['scope']['earlier'].items())
         and sha(ROOT/'diverse/traces.zip')==last['scope']['traces']
         and sha(ROOT/'diverse/results.json')==last['scope']['results']
         and more['freeze']==last['scope']['parent'],'study links')
    counts,advantages = Counter(),[]
    for case in old['cases'].values():
        for g in range(1,4):
            rates = case['slopes']
            for h in range(g):
                need(rates[f'w-{g}-{h}-1']-rates[f'w-{g}-{g}-1']==OFFSET[g-h],'old offset')
                counts[g-h] += 1
    with ZipFile(ROOT/'device/traces.zip') as z:
        fw = z.read('fw/guest.bin')
    grids = [b''.join(pack('<Q',int(x,16)) for x in batch)
             for batch in more['selection']['grids']]
    need(len(grids)==12 and len(set(grids))==12,'batches')
    with ZipFile(ROOT/'diverse/traces.zip') as a,ZipFile(ROOT/'stale/traces.zip') as b:
        for name in ('pen_optical','pen_semeion'):
            first = old['cases'][name]
            history = first['history']
            for i,grid in enumerate(grids):
                for g in range(1,4):
                    pair = more['cases'][name][str(g)]['batches'][i]
                    label = f'{name}-{i+1:02}-{g}-'
                    args = (fw,history[g])
                    ref = read(a,label+'W',*args,history[g],grid,pair['W'])
                    need(ref[1][4]==[(k<<16)|v for k,v in first['scores'][g]] and
                         ref[1][5]==[history[g+1]],'decisions')
                    need(read(a,label+'P',*args,0,grid,pair['P'])==ref,'programmable mismatch')
                    advantages.append(pair['P']-pair['W'])
                    need(advantages[-1]==pair['P_minus_W'],'paired advantage')
                    for h in range(g):
                        methods = pair if not h else last['cases'][name][str(g)]['batches'][i]
                        rate = methods['W'+str(h)]
                        need(read(b if h else a,label+'W'+str(h),*args,history[h],grid,rate)==ref,
                             'wired mismatch')
                        need(rate-pair['W']==OFFSET[g-h],'new offset')
                        counts[g-h] += 1
        reject(read,b,label+'W2',*args,history[2],grids[0],rate)
        reject(read,b,label+'W2',*args,history[1],grid,rate)
        reject(read,b,label+'W2',*args,history[2],grid,rate-1)
        reject(read,a,label+'P',*args,0,grid,pair['W'])
    need(counts=={1:87,2:58,3:29} and len(advantages)==72,'coverage')
    print('Wired comparisons by missed layers',counts)
    print('P minus current W',min(advantages),max(advantages),'ticks')


if __name__=='__main__':
    check()
