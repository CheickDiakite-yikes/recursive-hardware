"""Generate independent streams. Adjacent batches share a wiring regime, never an answer."""
import hashlib,random,struct,json,sys
from .data import require,rng,pack,synthetic,digits,digit_batch,DIGEST
from .units import Path,sha,save
from .execute import digest

def batches(cfg,where):
    for seed in cfg['seeds']:
        for t in range(12):
            sample=lambda part:synthetic(seed,t//3,t%3,part)
            yield f's{seed}-{t:02}',sample('fit'),sample('test')
    if cfg['digits']:
        images=digits(where,'tra')
        if cfg['digits']=='development':
            for j in range(12):
                yield f'dev{j:02}',digit_batch(images,'tra',j,1,18),digit_batch(images,'tra',12+j,1,18)
        else:
            # Test labels are never serialized into a guest payload.
            test=digits(where,'tes')
            for j in range(36):
                yield f'uci{j:02}',digit_batch(images,'tra',j+24,1,18),digit_batch(test,'tes',j,1,18)

def manifest(cfg,where):
    doc={k:[digest(pack(r)),digest(pack(v))] for k,r,v in batches(cfg,where)}
    all_hashes=[x for row in doc.values() for x in row]
    require(len(set(all_hashes))==len(all_hashes),'duplicate input')
    return doc

def order(seed):
    tail=list(range(1,12))
    rng('permutation',seed).shuffle(tail)
    return [0]+tail
