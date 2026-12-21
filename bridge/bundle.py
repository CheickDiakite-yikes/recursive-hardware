"""Self-contained archive of the public AIGs and the actual readback BLIF files."""
from pathlib import Path
import json
import lzma
import sys
from tools.record import require
from .maps import HERE, digest, designs, atomic
from .cuts import network, prove


def read(label):
    return json.loads((HERE/(label+".json")).read_bytes())


def pack(root):
    data=bytearray()
    for entry in read("sources")["designs"]:
        src=Path(entry["source"])
        for path in [src,root/(src.stem+".blif")]:
            contents=path.read_bytes()
            data.extend(len(contents).to_bytes(4,"little"))
            data.extend(contents)
    atomic(HERE/"networks.xz",lzma.compress(data,preset=5))


def audit():
    raw=lzma.decompress((HERE/"networks.xz").read_bytes())
    pos=0
    def take():
        nonlocal pos
        size=int.from_bytes(raw[pos:pos+4],"little")
        pos+=4
        payload=raw[pos:pos+size]
        pos+=size
        require(len(payload)==size,"archive ended early")
        return payload
    records=read("cec")
    local=read("local")
    live=read("live")
    got=bytearray()
    passed=0
    for (name,cells),row in zip(designs(),read("sources")["designs"],strict=True):
        src,blif=take(),take()
        require(digest(src)==row["source_sha256"] and digest(blif)==records[name]["sha"],"net digest")
        mapped=network(blif.decode())[2]
        tables=[(len(p),t) for p,t in mapped.values() if len(p)>1]
        for (width,word),(n,t) in zip(cells,tables,strict=True):
            require(width==n and int.from_bytes(word,"little")==
                    t*(0xffffffff//((1<<(1<<n))-1)),"wrong LUT table")
        first,count=live["blocks"][name]
        require(count==records[name]["decoded"]==len(cells)//32*32 and first*4==len(got),"ordering")
        got.extend(b"".join(w for _,w in cells[:count]))
        if records[name]["verdict"]=="pass":
            passed+=1
        else:
            require(name=="hyp" and records[name]["verdict"]=="local","unresolved network")
            require(prove(src,blif.decode())==local[name],"cut proof")
    require(pos==len(raw) and passed==19 and digest(got)==live["expected"],"bundle")
    require(records["bar-fault"]["verdict"]=="different","fault")
    print("Checked AIG and BLIF digests, all truth tables and the 128-output cut proof.")


if __name__=="__main__":
    if len(sys.argv)==2:
        pack(Path(sys.argv[1]))
    audit()
