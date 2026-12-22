"""Compile ordered binary templates into a registered, one-result-per-clock classifier."""
from argparse import ArgumentParser
from pathlib import Path
import json
from . import support
from .data_model import model
from .split import FULL
from .oracle import predict
from .hardware import rtl as extension
from tools.record import require, save


def centers_from(path):
    if path is None:
        return model()
    data = json.loads(Path(path).read_text())
    require(type(data) is list and len(data)==10 and all(
        type(t) is str and len(t)==16 and all(c in '0123456789abcdefABCDEF' for c in t)
        for t in data), 'expected ten fixed-width 16-digit hex strings')
    return tuple(int(t,16) for t in data)


def network(centers, keep):
    """Explicit balanced seven-bit sums and a balanced argmin with lower-index ties."""
    require(len(centers)==10 and type(keep) is int and 0<=keep<=FULL, 'classifier type')
    support.mask(centers)
    lines = ['module rank(input [63:0] x, output [3:0] digit);']
    picks = []
    for c,t in enumerate(centers):
        terms = [f"{{6'b0, {'~' if t>>i&1 else ''}x[{i}]}}" for i in range(64) if keep>>i&1]
        if not terms:
            terms = ["7'd0"]
        while len(terms)>1:
            terms = [f'({a} + {b})' for a,b in zip(terms[::2],terms[1::2])] + (
                [terms[-1]] if len(terms)%2 else [])
        lines.append(f"wire [6:0] d{c} = {terms[0]};")
        lines.append(f"wire [10:0] c{c} = {{d{c}, 4'd{c}}};")
        picks.append(f'c{c}')
    i = 0
    while len(picks)>1:
        new = []
        for a,b in zip(picks[::2],picks[1::2]):
            lines.append(f'wire [10:0] best{i} = {a} < {b} ? {a} : {b};')
            new.append('best'+str(i))
            i += 1
        picks = new+([picks[-1]] if len(picks)%2 else [])
    lines.extend([f'assign digit = {picks[0]}[3:0];', 'endmodule',
                  'module classifier(input clk, input [63:0] pixels, output reg [3:0] digit);',
                  'reg [63:0] sample;', 'wire [3:0] winner;', 'rank u(sample,winner);',
                  'always @(posedge clk) begin sample <= pixels; digit <= winner; end',
                  'endmodule',''])
    return '\n'.join(lines)


def export(out,centers):
    proof = support.certificate(centers)
    keep = proof['mask']
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    save(out/'templates.json', [f'{t:016x}' for t in centers])
    save(out/'certificate.json', proof)
    for name, text in [('reference',network(centers,FULL)), ('classifier',network(centers,keep)),
                       ('static_pcpi',extension(keep)), ('live_pcpi',extension(None))]:
        (out/(name+'.v')).write_text(text)
    return dict(directory=str(out),mask=f'{keep:016x}',positions=keep.bit_count(),
                witnesses=len(proof['witnesses']))


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument('--templates',type=Path,help='JSON array of ten 16-hex-digit templates')
    cmd = p.add_subparsers(dest='command',required=True)
    cmd.add_parser('compile').add_argument('directory',type=Path)
    cmd.add_parser('check').add_argument('certificate',type=Path)
    cmd.add_parser('predict').add_argument('pixels',help='16 hex digits or eight 0/1 rows separated by /')
    args = p.parse_args()
    centers = centers_from(args.templates)
    if args.command=='compile':
        result = export(args.directory,centers)
    elif args.command=='check':
        support.check(json.loads(args.certificate.read_text()),centers)
        result = dict(valid=True,positions=support.mask(centers).bit_count())
    else:
        raw = args.pixels
        if '/' in raw:
            rows = raw.split('/')
            require(len(rows)==8 and all(len(s)==8 and set(s)<={'0','1'} for s in rows), '8x8 input')
            x = int(''.join(rows)[::-1],2)
        else:
            require(len(raw)==16 and all(ch in '0123456789abcdefABCDEF' for ch in raw),'hex input')
            x = int(raw,16)
        keep = support.mask(centers)
        label = predict(x,centers,keep)
        require(label==predict(x,centers,FULL), 'prediction changed')
        result = dict(digit=label,pixels=f'{x:016x}',used=keep.bit_count(),
                      distances=[((x^c)&keep).bit_count() for c in centers])
    print(json.dumps(result,sort_keys=True))


if __name__=='__main__':
    main()
