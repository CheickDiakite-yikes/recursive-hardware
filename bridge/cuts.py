"""Prove a mapped network by propagating exact local truth tables over the input AIG.

The witness at each mapped net is a set of original signed literals. Every
member implements the mapped net. A missing match gives 'unresolved'.
"""
from collections import defaultdict, deque
from pathlib import Path
import json
import sys
from .maps import SOURCE, HERE, digest


def need(ok,msg):
    if not ok:
        raise ValueError(msg)


def aig(data):
    first,raw=data.split(b"\n",1)
    tag,*fields=first.split()
    m,ni,nl,no,na=map(int,fields)
    need(tag==b"aig" and nl==0 and m==ni+na,"combinational binary AIG required")
    pos=0
    outs=[]
    for _ in range(no):
        j=raw.index(b"\n",pos)
        outs.append(int(raw[pos:j]))
        pos=j+1
    def delta():
        nonlocal pos
        d=shift=0
        while True:
            b=raw[pos]
            pos+=1
            d|=(b&127)<<shift
            if b<128:
                return d
            shift+=7
    parents=[None]*(m+1)
    fan=[[] for _ in range(m+1)]
    for i in range(ni+1,m+1):
        a=2*i-delta()
        b=a-delta()
        need(0<=b<=a<2*i,"invalid AIG edge")
        parents[i]=(a,b)
        fan[a>>1].append(i)
        fan[b>>1].append(i)
    labels={}
    for line in raw[pos:].splitlines():
        if line==b"c":
            break
        if line.strip():
            key,value=line.decode().split(" ",1)
            need(key not in labels,"duplicate symbol")
            labels[key]=value
    inputs={labels[f"i{i}"]:2*i+2 for i in range(ni)}
    outputs={labels[f"o{i}"]:x for i,x in enumerate(outs)}
    need(len(inputs)==ni and len(outputs)==no,"AIG symbols")
    return inputs,outputs,parents,fan


def network(blif):
    chunks=blif.replace(chr(92)+"\n"," ").split("\n.names ")
    header=chunks[0].splitlines()
    def ports(label):
        row,=[x for x in header if x.startswith(label+" ")]
        return row.split()[1:]
    cells={}
    for chunk in chunks[1:]:
        title,*body=chunk.splitlines()
        *pins,y=title.split()
        need(y not in cells and len(pins)<=5,"multiple drivers or width")
        lines=[]
        for row in body:
            if row.startswith("."):
                need(row==".end","unexpected directive")
                break
            if row.strip():
                fields=row.split()
                if not pins:
                    fields=["",*fields]
                need(len(fields)==2 and fields[1] in ("0","1") and
                     len(fields[0])==len(pins) and set(fields[0])<=set("01-"),"cube")
                lines.append(fields)
        need(len({bit for _,bit in lines})<=1,"mixed polarity")
        truth=0
        for i in range(1<<len(pins)):
            address=f"{i:05b}"[::-1]
            covered=any(all(x=="-" or x==address[j] for j,x in enumerate(pattern))
                        for pattern,_ in lines)
            if covered != bool(lines and lines[0][1]=="0"):
                truth|=1<<i
        cells[y]=(pins,truth)
    return ports(".inputs"),ports(".outputs"),cells


def prove(data,blif):
    src,dst,parents,fan=aig(data)
    pis,pos,cells=network(blif)
    need(len(src)==len(pis) and len(dst)==len(pos) and set(src)==set(pis) and
         set(dst)==set(pos) and not set(src)&set(cells),"interface")
    proved={s:[x] for s,x in src.items()}
    users=defaultdict(list)
    waits={}
    todo=deque()
    for y,(pins,_) in cells.items():
        waits[y]=sum(p not in src for p in pins)
        if not waits[y]:
            todo.append(y)
        for p in pins:
            users[p].append(y)
    tested=0
    while todo:
        name=todo.popleft()
        pins,truth=cells[name]
        bits=1<<len(pins)
        mask=(1<<bits)-1
        known={0:0}
        for i,p in enumerate(pins):
            half=1<<(1<<i)
            var=mask//(half+1)*half
            for lit in proved[p]:
                # When two pins coincide any one true representation suffices.
                known.setdefault(lit>>1,var^(mask if lit&1 else 0))
        q=deque(known)
        matches=[]
        while q:
            u=q.popleft()
            if known[u]==truth:
                matches.append(2*u)
            elif known[u]==mask^truth:
                matches.append(2*u+1)
            for j in fan[u]:
                if j in known:
                    continue
                a,b=parents[j]
                if a>>1 in known and b>>1 in known:
                    x=known[a>>1]^(mask if a&1 else 0)
                    y=known[b>>1]^(mask if b&1 else 0)
                    known[j]=x&y
                    q.append(j)
                    tested+=1
        need(matches,("unmatched",name,pins,truth,len(known),len(proved)))
        proved[name]=matches
        for u in users[name]:
            waits[u]-=1
            if not waits[u]:
                todo.append(u)
    need(len(proved)==len(cells)+len(src),"cycle or missing net")
    need(all(x in proved.get(name,[]) for name,x in dst.items()),"output not proved")
    return dict(inputs=len(src),outputs=len(dst),cells=len(cells),expanded=tested,
                source=digest(data),rebuilt=digest(blif.encode()))
