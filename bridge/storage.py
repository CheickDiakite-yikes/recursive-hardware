"""Exact charged, byte-packed comparison. A static decoder may implement either order."""
from collections import Counter
from itertools import permutations
import json
from pathlib import Path
import subprocess
import sys
import zlib

from .codec import encode, decode
from .maps import HERE, designs, atomic, digest, dump
from .pins import order, permute
from .study import variants


def solutions(binary, blocks):
    raw = "".join(b"".join(block).hex()+"\n" for block in blocks)
    p = subprocess.run([binary], input=raw, capture_output=True, timeout=60, check=True, text=True)
    for words,line in zip(blocks,p.stdout.splitlines(),strict=True):
        cost,*ds = line.split()
        ds = [bytes.fromhex(s) for s in ds]
        if not 1<=len(ds)<=4 or len(set(ds))!=len(ds):
            raise ValueError("table")
        yield int(cost),ds


def batch(binary, blocks):
    for words,(cost,ds) in zip(blocks,solutions(binary,blocks),strict=True):
        bits = encode(words,ds,cost,len(words))
        if decode(bits,len(words))!=words:
            raise ValueError("payload")
        yield int(cost),bits


def verify16(binary):
    references = json.loads(zlib.decompress((HERE/"blocks.zlib").read_bytes()))[1:]
    inputs = []
    for name,c in designs():
        for v,seq in variants(c):
            for j in range(len(seq)//16):
                inputs.append(seq[16*j:16*j+16])
    for ref,(best,_) in zip(references,batch(binary,inputs),strict=True):
        if best!=ref[7]:
            raise ValueError(ref)
    return len(inputs)


def bits_to_bytes(n):
    return (n+7)//8


def main(binary,root):
    nchecked = verify16(binary)
    print("crosschecked", nchecked, flush=True)
    forbidden = {(r["design"],r["variant"],r["block"])
                 for r in json.loads((HERE/"certificates.json").read_bytes()) if r["length"]==32}
    reports, totals, ledger = {},Counter(),[]
    for name,cells in designs():
        seq = [w for _,w in cells]
        n,tail = divmod(len(seq),32)
        sizes, codes = {},{}
        for a,b in permutations(range(5),2):
            p = order(a,b) if (a,b)!=(1,0) else (4,3,2,1,0)
            label = "".join(map(str,order(a,b)))
            remap = [permute(w,p) for w in seq[:32*n]]
            blocks = [remap[j*32:j*32+32] for j in range(n)]
            bits = 0
            codes[label]=[]
            inverse = tuple(p.index(i) for i in range(5))
            for j,(cost,stream) in enumerate(batch(binary,blocks)):
                original = [permute(w,inverse) for w in decode(stream,32)]
                if original!=seq[j*32:j*32+32]:
                    raise ValueError("pin inverse")
                bits += len(stream)
                codes[label].append(stream)
                ledger.append((name,label,j,cost,len(stream),digest(stream.encode())[:16]))
            sizes[label]=bits_to_bytes(bits+32*tail)
        totals.update(sizes)
        a,b = codes["01234"],codes["23410"]
        modes = {}
        for constrained in [False,True]:
            lengths,flags = [],[]
            for j,(x,y) in enumerate(zip(a,b,strict=True)):
                opts = [(len(s),bit) for bit,(v,s) in enumerate([("primary",x),("reverse",y)])
                        if not constrained or (name,v,j) not in forbidden]
                length,bit = min(opts)
                lengths.append(length+1)
                flags.append(str(bit))
            modes["avoid" if constrained else "choose"] = dict(
                bytes=bits_to_bytes(sum(lengths)+32*tail),flags="".join(flags))
        reports[name]=dict(cells=len(seq),blocks=n,tail=tail,
                           single=sizes, best=min(sizes.values()), **modes)
        print(name, n, flush=True)
    raw = json.dumps(ledger,separators=(",",":")).encode()
    atomic(root/"storage.zlib",zlib.compress(raw,9))
    results = dict(fixed=dict(totals), best_fixed=min(totals.values()),
                   best_per_design=sum(v["best"] for v in reports.values()),
                   choose=sum(v["choose"]["bytes"] for v in reports.values()),
                   avoid=sum(v["avoid"]["bytes"] for v in reports.values()),
                   crosschecked_16=nchecked, checked_32=len(ledger), designs=reports,
                   ledger_sha256=digest(raw))
    dump(root/"storage.json",results)
    print({k:v for k,v in results.items() if k!="designs"})


if __name__=="__main__":
    main(Path(sys.argv[1]),Path(sys.argv[2]))
