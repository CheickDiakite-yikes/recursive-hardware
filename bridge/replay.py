"""Clean, serial, time-bounded recomputation. Requires Python >=3.10 and C++17."""
import argparse
from pathlib import Path
import json
import sys
import zlib
from tools.record import Run, require, sha
from .maps import HERE, dump


def compare(folder,names):
    for name in names.split():
        before=(HERE/name).read_bytes()
        after=(folder/name).read_bytes()
        if name.endswith(".zlib"):
            before,after=map(zlib.decompress,(before,after))
        require(before==after,f"changed {name}")
        print("matched",name,flush=True)


def replay(root,full=False):
    run=Run(root)
    here=root/"result"
    here.mkdir()
    compiler=here/"best"
    run.call("compile","c++","-std=c++17","-Wall","-Wextra","-Werror","-O3","bridge/best.cpp","-o",compiler)
    def module(name,*args,limit=300):
        print(name,flush=True)
        run.call(name,"python3","-B","-m","bridge."+name,*args,timeout=limit)
    module("bundle")
    module("math_check",here/"math.json")
    module("harden",here/"hardened.json")
    compare(here,"math.json hardened.json")
    module("check",here/"certificates.json")
    module("verify",compiler,here/"verification.json")
    compare(here,"certificates.json verification.json")
    module("packed",here/"packed.json")
    compare(here,"packed.json")
    module("study",here)
    compare(here,"blocks.zlib counts.json witnesses.json")
    if full:
        module("longer",here/"longer",limit=900)
        compare(here/"longer","paths.zlib extensions.json")
        module("pins",here/"perm",limit=900)
        module("cover",here/"perm",limit=900)
        compare(here/"perm","cover.json scans.zlib")
        module("storage",compiler,here,limit=600)
        compare(here,"storage.json storage.zlib")
        module("stage",compiler,here,limit=600)
        compare(here,"install.json install.zlib")
        module("rivals",here,limit=600)
        compare(here,"rivals.json greedy.zlib")
    print("all selected outputs match",flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("dir",type=Path)
    p.add_argument("--full",action="store_true")
    opts=p.parse_args()
    replay(opts.dir,opts.full)
