"""Serial decoder simulation and matched, stand-alone ECP5 routes."""
import json
from pathlib import Path
import sys

from tools.record import Run, require, sha
from .maps import designs, HERE, dump, atomic
from .storage import batch, bits_to_bytes
from .pins import permute


def ports():
    lines=[]
    labels={"load":"enable","trap":"data","index[0]":"valid","index[1]":"error"}
    for line in Path("rewire/shared.lpf").read_text().splitlines():
        name=line.split('"')[1]
        if name not in labels and name not in {"clk","resetn"} and not name.startswith("payload["):
            continue
        lines.append(line.replace(name,labels.get(name,name)))
    require(len(lines)==76,"pin count")
    return "\n".join(lines)+"\n"


def inputs(root,oracle):
    refs=json.loads((HERE/"storage.json").read_bytes())
    require(refs["fixed"]["23401"]==refs["best_fixed"],"order")
    expected=bytearray()
    plans={q:bytearray() for q in ["fixed","choose","avoid"]}
    plan_bytes={q:0 for q in plans}
    blocks={}
    for name,cells in designs():
        count,tail=divmod(len(cells),32)
        seq=[w for _,w in cells[:32*count]]
        blocks[name]=[len(expected)//4,len(seq)]
        expected.extend(b"".join(seq))
        options=[]
        for p in [(2,3,4,0,1),(0,1,2,3,4),(4,3,2,1,0)]:
            ws=[permute(w,p) for w in seq]
            options.append([s for _,s in batch(oracle,[ws[i:i+32] for i in range(0,len(seq),32)])])
        for label,stream in plans.items():
            before=len(stream)
            if label=="fixed":
                stream.extend("".join(options[0]).encode())
            else:
                flags=refs["designs"][name][label]["flags"]
                require(len(flags)==count,"flags")
                for i,b in enumerate(flags):
                    stream.extend((b+options[1+int(b)][i]).encode())
            plan_bytes[label]+=bits_to_bytes(len(stream)-before)+4*tail
    atomic(root/"expected",expected)
    for label,stream in plans.items():
        require(plan_bytes[label]==refs[{"fixed":"best_fixed"}.get(label,label)],label)
        atomic(root/label,stream)
    return dict(blocks=blocks, words=len(expected)//4, expected=sha(root/"expected"),
                plans={q:dict(bits=len(s),sha=sha(root/q)) for q,s in plans.items()})


def simulate(r,root,select):
    build=r.d/"obj"
    r.call("build","verilator","--cc","--exe","--build","-j",1,"--top-module","decoder",
           "--Mdir",build,f"-GSELECT={select}","bridge/decoder.v","bridge/readback.cpp",timeout=120)
    exe=build/"Vdecoder"
    plans=["choose","avoid"] if select else ["fixed"]
    for label in plans:
        for pausing in (0,23):
            name=label+str(pausing)
            dest=r.d/(name+".bin")
            log=r.call(name,exe,root/label,root/"expected",dest,pausing,0)
            require(sha(dest)==sha(root/"expected"),"wrong decoding")
            print(label,log.strip(),flush=True)
    bad=r.d/"malformed"
    # Mode 1 and four legal two-byte stamps, followed by the unused token 260.
    atomic(bad,(("0"*select)+"1"+"0"*136+f"{260:09b}").encode())
    r.call("reject",exe,bad,root/"expected",r.d/"unused",0,1)
    # Alter one golden output byte. The comparator must fail at that exact byte.
    first=bytearray((root/"expected").read_bytes())
    first[0]^=1
    atomic(r.d/"wrong",first)
    try:
        r.call("negative",exe,root/plans[0],r.d/"wrong",r.d/"bad-readback",0,0)
    except RuntimeError as error:
        require(error.args[0].get("exit")==6 and
                "wrong INIT byte 0 " in (r.d/"negative.err").read_text(),"wrong failure")
    else:
        raise ValueError("negative missed")


def route(r,select,top="decoder",param="SELECT"):
    net=r.d/"net.json"
    atomic(r.d/"pins.lpf",ports().encode())
    r.call("synth","yosys","-p",f"read_verilog bridge/{top}.v; chparam -set {param} {select} {top}; "
           f"synth_ecp5 -nowidelut -top {top} -json {net}")
    out=[]
    for seed in [7,19,41]:
        report=r.d/f"route{seed}.json"
        r.call("pnr"+str(seed),"nextpnr-ecp5","--25k","--package","CABGA381","--speed","6",
               "--freq","25","--seed",seed,"--threads","1","--json",net,
               "--report",report,"--textcfg",r.d/f"top{seed}.config","--timing-allow-fail",
               "--lpf",r.d/"pins.lpf")
        data=json.loads(report.read_bytes())
        timing,=data["fmax"].values()
        row=dict(seed=seed,mhz=timing["achieved"], **{k:v["used"] for k,v in data["utilization"].items()})
        out.append(row)
    return out


def main(root,oracle):
    root.mkdir(exist_ok=True,parents=True)
    require(not any(root.glob("*.json")),"existing evidence, use a fresh TAG")
    info = inputs(root,oracle)
    info.update(rtl=sha(HERE/"decoder.v"),harness=sha(HERE/"readback.cpp"))
    dump(root/"frames.json",info)
    for key,select in [("fixed",0),("select",1)]:
        receipt=root/(key+".json")
        r=Run(root/(key+"-rtl"))
        simulate(r,root,select)
        routes=route(r,select)
        dump(receipt,routes)
        info[key]=json.loads(receipt.read_bytes())
        print(key,[(v["TRELLIS_COMB"],v["TRELLIS_FF"],round(v["mhz"],2)) for v in info[key]],flush=True)
    dump(root/"live.json",info)


if __name__=="__main__":
    main(Path(sys.argv[1]),Path(sys.argv[2]))
