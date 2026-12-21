"""Replay bit-capped paths on two matched serial readers. External block framing."""
from collections import Counter
from pathlib import Path
import sys

from tools.record import Run, require, sha
from .maps import HERE, designs, dump, atomic, digest
from .study import variants
from .check import cost_fn, initial, candidates
from .codec import tokens, encode
from .verify import load
from .live import route
from .packed import price


def pack(block, ds):
    stream=[t for w in block for t in tokens(w,ds)]
    if len(ds)==4:
        return encode(block,ds,len(stream),len(block))
    require(len(ds)==5,"slot count")
    table="".join(f"{len(s)-2:02b}"+"".join(f"{b:08b}" for b in s.ljust(4,b"\0")) for s in ds)
    bits="111"+table+"".join(f"{t:09b}" for t in stream)
    require(len(bits)==173+9*len(stream) and len(bits)<=1+32*len(block),"size")
    return bits


def records():
    outputs={k:[] for k in ("direct","four","five","staged","proof","proof4")}
    report=[]
    seq={n:dict(variants(c)) for n,c in designs()}
    evidence=load("packed")
    for r,cert in zip(evidence,load("certificates"),strict=True):
        n,v,k,i=(r[x] for x in ["name","variant","length","index"])
        require([n,v,k,i]==[cert[x] for x in ["design","variant","length","block"]],"key")
        block=seq[n][v][i*k:i*k+k]
        verify=cost_fn(block)
        expected=b"".join(block).hex()
        pool=set(candidates(block))
        old=None
        lengths=[]
        for cap,value,row in r.get("path") or [r["start"]]:
            ds=sorted(bytes.fromhex(t) for t in row)
            state=frozenset(ds)
            require(len(ds)==len(state) and state<=pool,"invalid stamps")
            require(value==verify(state) and cap==price(k,len(ds),value),"incorrect value")
            if old is None:
                require(state==initial(block),"wrong start")
            else:
                require(old!=state and len(old-state)<=1 and len(state-old)<=1,"multi-write")
            old=state
            bits=pack(block,ds)
            lengths.append(len(bits))
            packet=(bits,expected)
            outputs["five"].append(packet)
            if len(ds)==4:
                outputs["four"].append(packet)
            if r["status"]=="open":
                outputs["proof"].append(packet)
                if len(ds)==4:
                    outputs["proof4"].append(packet)
                if len(lengths)>1:
                    outputs["staged"].append(packet)
        require(len(old)==4 and max(lengths)==lengths[0],"capacity")
        if r["status"]!="raw_optimal":
            require(lengths[-1]<lengths[0],"no saving")
        if r["status"]=="open":
            require(1+136+9*cert["peak"]>lengths[0] and lengths[0]<1+32*k,"barrier")
            outputs["direct"].append(packet)
        report.append([n,v,k,i,lengths])
    require(Counter(r["status"] for r in evidence)==dict(open=37,raw_optimal=1,raw_open=1),"cases")
    return outputs,report


def write(records,path):
    data="".join(f"{bits} {hexdata}\n" for bits,hexdata in records).encode()
    atomic(path,data)
    return dict(frames=len(records),bits=sum(len(x) for x,_ in records),
                words=sum(len(y)//8 for _,y in records),sha256=digest(data))


def simulate(r,top,extend,labels,info):
    build=r.d/"obj"
    r.call("build","verilator","--cc","--exe","--build","-j",1,"--top-module","stager",
           "--Mdir",build,f"-GEXTEND={extend}","bridge/stager.v","bridge/framed.cpp",timeout=120)
    exe=build/"Vstager"
    for key in labels:
        ref=info[key]
        for pause in (0,23):
            out=r.call(key+str(pause),exe,top/key,pause,0)
            pauses=sum((len(x.split()[0])+22)//23 for x in (top/key).read_text().splitlines()) if pause else 0
            require(list(map(int,out.split()))==[ref["frames"],ref["bits"],ref["words"],pauses],"counts")
    bad=["1"+"0"*136+f"{260:09b}", "1"+"11"+"0"*170+f"{261:09b}" if extend else "111"]
    write([(s,"00") for s in bad],r.d/"bad")
    r.call("reject",exe,r.d/"bad",0,1)
    bit,raw=(top/"direct").read_text().splitlines()[0].split()
    write([(bit,f"{int(raw[:2],16)^1:02x}"+raw[2:])],r.d/"wrong")
    try:
        r.call("negative",exe,r.d/"wrong",0,0)
    except RuntimeError as error:
        require(error.args[0]["exit"]==9 and "wrong byte 0 in frame 1" in
                (r.d/"negative.err").read_text(),"unexpected fault")
    else:
        raise ValueError("missed error")


def main(root):
    root.mkdir(parents=True,exist_ok=False)
    inputs,report=records()
    info={k:write(v,root/k) for k,v in inputs.items()}
    data=dict(plans=info,cases=report,rtl=sha(HERE/"stager.v"),harness=sha(HERE/"framed.cpp"))
    for extend,key in enumerate(("four","five")):
        r=Run(root/("extended" if extend else "base"))
        simulate(r,root,extend,[key,"direct","staged","proof"] if extend else [key,"direct","proof4"],info)
        data[key]=route(r,extend,"stager","EXTEND")
        print(key,[(v["TRELLIS_COMB"],v["TRELLIS_FF"],round(v["mhz"],2)) for v in data[key]],flush=True)
    dump(root/"readers.json",data)


if __name__=="__main__":
    main(Path(sys.argv[1]))
