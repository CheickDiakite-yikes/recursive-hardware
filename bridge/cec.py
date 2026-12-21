"""Rebuild each mapped network from the simulated output and check its original AIG."""
from pathlib import Path
import json
import sys

from tools.record import Run, require, sha
from .maps import HERE, dump, designs
from .cuts import prove


def replace(blif, cells):
    head,*chunks = blif.split("\n.names ")
    out=[head]
    idx=0
    for chunk in chunks:
        line,*body = chunk.replace(chr(92)+"\n", " ").splitlines()
        n=len(line.split())-1
        if n<2:
            out.append(chunk)
            continue
        width,w=cells[idx]
        require(n==width,"width")
        bits=int.from_bytes(w,"little")
        cubes=[f"{a:0{n}b}"[::-1]+" 1" for a in range(1<<n) if (bits>>a)&1]
        require(cubes,"constant mapped to zero")
        out.append("\n".join([line,*cubes,*(x for x in body if x.startswith("."))]))
        idx+=1
    require(idx==len(cells),"tail")
    return "\n.names ".join(out).rstrip()+"\n"


def main(maps,live,root):
    r=Run(root)
    log=json.loads((live/"live.json").read_bytes())
    recovered=(live/"select-rtl"/"avoid23.bin").read_bytes()
    result={}
    local={}
    sources={Path(d["source"]).stem:d for d in json.loads((HERE/"sources.json").read_bytes())["designs"]}
    for n,c in designs():
        source=Path(sources[n]["source"])
        require(sha(source)==sources[n]["source_sha256"],"changed source")
        offset,size=log["blocks"][n]
        block=[(w,recovered[4*(offset+j):4*(offset+j+1)]) for j,(w,_) in enumerate(c[:size])]
        require(block==c[:size],"bad output")
        blif=(maps/n/"mapped.blif").read_text()
        for bad in ([False,True] if n=="bar" else [False]):
            label=n+("-fault" if bad else "")
            cells=block+c[size:]
            if bad:
                # Toggle minterm zero of the LUT driving result[0].
                w,data=cells[0]
                cells[0]=(w,bytes([data[0]^1])+data[1:])
            net=r.d/(label+".blif")
            net.write_text(replace(blif,cells))
            try:
                local[label]=prove(source.read_bytes(),net.read_text())
            except ValueError as err:
                local[label]=dict(unresolved=str(err))
            dump(root/"local.json",local)
            # Two ABC attempts on hyp timed out. Keep that outcome and use
            # the separate cut proof for this network on future replays.
            if label=="hyp":
                require("outputs" in local[label],"missing hyp proof")
                result[label]=dict(verdict="local",sha=sha(net),decoded=size,raw_tail=len(c)-size)
                dump(root/"cec.json",result)
                continue
            try:
                out=r.call(label,"yosys-abc","-q",f"cec -T 90 {source} {net}",timeout=110)
            except RuntimeError as ex:
                result[label]=dict(verdict="unresolved",exit=ex.args[0].get("exit"))
            else:
                verdict=("pass" if "Networks are equivalent" in out else
                         "different" if "Networks are NOT EQUIVALENT" in out else "unresolved")
                result[label]=dict(verdict=verdict,sha=sha(net),decoded=size,raw_tail=len(c)-size)
            dump(root/"cec.json",result)
            print(label,result[label]["verdict"],flush=True)
    require(all(v["verdict"]==("different" if k=="bar-fault" else "local" if k=="hyp" else "pass")
                for k,v in result.items()),"incomplete equivalence")


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
