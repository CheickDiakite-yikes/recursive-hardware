"""Task isolation. The guest sees one compressed truth table and a period count."""
import hashlib,json,random
from ring.rules.oracle import TEACHERS,teacher,target,digest
from ring.rules.logic import check

def stream(seed):
    return random.Random(int.from_bytes(hashlib.sha256(seed.encode('ascii')).digest(),'big'))

def schedules(cfg):
    if cfg['phase']=='development':
        return {s:teacher(s,13) for s in cfg['lineages']}
    check(cfg['phase']=='confirmatory','unknown phase')
    omitted={teacher(s,1)[0] for s in cfg['exclude_pilot']}
    roots=[r for r in TEACHERS if r not in omitted]
    selected=stream(cfg['root_key']).sample(roots,len(cfg['lineages']))
    return {s:[r]+stream(f"{cfg['root_key']}/rest/{s}").sample([x for x in TEACHERS if x!=r],12)
            for s,r in zip(cfg['lineages'],selected)}

def inputs(cfg,seed,seq):
    check(len(seq)==len(set(seq))==13,'sequence')
    out={}
    for j,d in enumerate(cfg['depths']):
        prefix=seq[:j+1]
        out[f'g{j}']=target(prefix,d,seed+100*(j+1),cfg['noise_pct'])
        for k,vd in enumerate(cfg['validation_depths']):
            out[f'v{j}_{k}']=target(prefix+[seq[3+2*j+k]],vd,1000000+seed*64+8*j+k,cfg['noise_pct'])
        out[f'h{j}']=target(prefix+[seq[9+j]],cfg['transfer_depth'],5000000+seed*64+j,cfg['noise_pct'])
    return out

def manifest(cfg):
    seqs=schedules(cfg)
    data={str(seed):{k:digest(t) for k,t in inputs(cfg,seed,seq).items()} for seed,seq in seqs.items()}
    all_hashes=[h for items in data.values() for h in items.values()]
    check(len(all_hashes)==len(set(all_hashes)),'duplicate test or validation task')
    return data

def commitment(cfg):
    return hashlib.sha256(json.dumps(manifest(cfg),sort_keys=True).encode()).hexdigest()
