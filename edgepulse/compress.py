"""Exploratory carry-save counter substitution for Pulse II.

Only synthesizes standalone counters or the extension. The mapped cell
counts are diagnostics. They cannot certify fit, timing, or whole-core area.
"""
from collections import Counter
import json
from pathlib import Path
import re

from tools.record import Run, require
from . import fold, hardware


def counter():
    """Reduce columns of equal weight via 3:2 compressors, then half adders.

    Feeding the sum back to the head of its column permits prefix sharing
    but can make a longer path than the original balanced sum.
    """
    columns = [[f'x[{i}]' for i in range(32)]] + [[] for _ in range(5)]
    lines = ['function [5:0] heap32;', 'input [31:0] x;']
    body = []

    def put(weight,expr):
        name = f't{len(body)}'
        lines.append(f'reg {name};')
        body.append(f'{name} = {expr};')
        columns[weight].insert(0,name)

    for i,bits in enumerate(columns):
        while len(bits)>=3:
            a,b,c = bits[:3]
            del bits[:3]
            put(i,f'{a}^{b}^{c}')
            put(i+1,f'({a}&{b}) | (({a}^{b})&{c})')
        if len(bits)==2:
            a,b = bits
            bits.clear()
            put(i,f'{a}^{b}')
            put(i+1,f'{a}&{b}')
    require(all(len(bits)==1 for bits in columns),'incomplete heap')
    output = ','.join(bits[0] for bits in reversed(columns))
    return '\n'.join(lines+['begin']+body+['heap32={'+output+'};','end','endfunction'])


def rewrite(original):
    """Substitute only exact six-bit count assignments in a generated unit."""
    require(original.count('wire [6:0] k =')==1 and 'heap32' not in original,
            'unknown or already rewritten unit')

    def replace(match):
        prefix,expr = match.groups()
        if re.fullmatch(r"sel\[\d\] \? e\d:6'b0",expr):
            return match[0]
        name = re.search(r'(\w+)\[0\]',expr)
        require(name and expr==hardware._count(name[1]),'unrecognized count')
        return prefix+'heap32('+name[1]+');'

    source,n = re.subn(r'(wire \[5:0\] \w+\s*=\s*)([^;]+);',replace,original)
    require(n>=2 and 'heap32(a)' in source and 'heap32(b)' in source,'missing base counters')
    return source.replace('wire [6:0] k =',counter()+'\nwire [6:0] k =')


def rtl(kind='parallel',mask=0):
    module = fold if kind in ('parallel','split','dual') else hardware
    return rewrite(module.rtl(kind,mask))


def prove(r,kind='parallel',mask=0):
    """Prove the standalone substitution only. Original PCPI proof still needed."""
    require((r.d/'extension.v').read_text()==rtl(kind,mask),'unexpected rewrite')
    miter = r.d/'counter.v'
    miter.write_text('module contract(input [31:0] x,output bad);\n'+counter()+
                     '\n'+hardware.REFERENCE+'\nwire [5:0] original = '+hardware._count('x')+
                     ';\nassign bad = heap32(x)!=original || heap32(x)!=count(x);\nendmodule\n')
    command = (f'read_verilog {miter}; prep -top contract; opt -full; techmap; opt -full; '
               'sat -verify -prove bad 0')
    log = r.call('counter-proof','yosys','-p',command,timeout=15)
    require('SUCCESS!' in log,'counter equivalence')


def compare(root):
    """Reproduce the extension-only comparison serially, with fresh logs."""
    for variant in ('original','heap'):
        r = Run(root/variant)
        design = r.d/'extension.v'
        design.write_text(fold.rtl('parallel') if variant=='original' else rtl())
        if variant=='heap':
            prove(r)
        for scale in ('single','extension'):
            src = design
            if scale=='single':
                src = r.d/'single.v'
                unit = ('module extension(input [31:0] a,output [5:0] z);\n')
                if variant=='heap':
                    unit += counter()+'\nassign z=heap32(a);'
                else:
                    unit += 'assign z='+hardware._count('a')+';'
                src.write_text(unit+'\nendmodule\n')
            net = r.d/(scale+'.json')
            r.call(scale,'yosys','-p',f'read_verilog {src}; synth_ecp5 -nowidelut '
                   f'-top extension -json {net}',timeout=35)
            cells = json.loads(net.read_bytes())['modules']['extension']['cells']
            counts = Counter(cell['type'] for cell in cells.values())
            print(variant,scale,dict(counts),flush=True)


if __name__=='__main__':
    import sys
    compare(Path(sys.argv[1]))
