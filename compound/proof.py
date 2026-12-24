"""Direct, conditional combinational comparison against the actual bank RTL."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from .study import archive, digest, replace, OLD_SHA
from tools.record import require, save

# Inside an extension call, permit exactly the installed IDs. Outside a call
# permit arbitrary opcode bits. This also checks reset and invalid responses.
TOP = """
module replay(input resetn, valid, input [31:0] op, C, B, output mismatch);
wire [7:0] id = {op[12],op[31:25]};
wire call = resetn && valid && (op & 32'h607f) == 32'h2b;
wire installed = @INSTALLED@;
wire [34:0] a,b;
specific s(resetn,valid,op,C,B,a[34],a[33],a[32],a[31:0]);
bank f(resetn,valid,op,C,B,b[34],b[33],b[32],b[31:0]);
assign mismatch = (!call || installed) && (a != b);
endmodule
"""


def check(a, name, root, mutate=False, unrestricted=False):
    def get(which, label):
        data = a.raw('cores/'+which+'/extension.v')
        require(digest(data) == a.cores[which]['rtl_sha'], 'bad RTL')
        return replace(data.decode(), 'module extension(', 'module '+label+'(')
    bank = get('all', 'bank')
    if mutate:
        bank = replace(bank, '(B^out)', '(B^out^1)')
    ids = a.cores[name]['ids']
    legal = "1'b1" if unrestricted else ' || '.join("id==8'd%d"%x for x in ids) or "1'b0"
    text = bank + get(name, 'specific') + TOP.replace('@INSTALLED@', legal)
    (root/'pair.v').write_text(text)
    script = ('read_verilog pair.v; prep -top replay -flatten; opt; '
              'sat -prove mismatch 0 -show-inputs -show mismatch -dump_json witness.json')
    file = root/'witness.json'
    file.unlink(missing_ok=True)
    out = subprocess.run(['yosys','-p',script], cwd=root, text=True,
                         capture_output=True, check=True, timeout=45).stdout
    if mutate or unrestricted:
        require('SAT proof finished - model found: FAIL!' in out and file.exists(), 'missing counterexample')
        witness = {s['name']: s['data'][0] if 'data' in s else s['wave'][0]
                   for s in json.loads(file.read_text())['signal']}
        require(witness['mismatch']=='1' and witness['valid']==witness['resetn']=='1', witness)
        op = int(witness['op'],2)
        rule = (op>>25) | ((op>>5)&128)
        require((op&0x607f)==0x2b and (rule in ids) == mutate, witness)
        return dict(rule=rule, **witness)
    require('SAT proof finished - no model found: SUCCESS!' in out and not file.exists(), 'unresolved '+name)
    return digest(text.encode())


def run(pilot):
    a = archive()
    names = sorted(set(a.cores)-{'all'})
    require(len(names)==288 and a.cores['all']['ids']==list(range(256)), 'coverage')
    with tempfile.TemporaryDirectory() as path:
        root = Path(path)
        bad = check(a,'29-177',root,mutate=True)
        missing = check(a,'29-177',root,unrestricted=True)
        if pilot:
            names=['empty','177','29-177','29-56-177']
        proofs = {n:check(a,n,root) for n in names}
        print(len(proofs),'equal on supported calls. Flipped bit exposed on',bad['rule'],
              'and unrestricted comparison failed on',missing['rule'])
        return dict(archive=OLD_SHA, miters=proofs, mutation=bad, unrestricted=missing)


if __name__=='__main__':
    args=sys.argv[1:]
    require(args in ([],['pilot'],['--write']), 'pilot | --write | no args')
    data=run(args==['pilot'])
    path=Path('compound/proof.json')
    if args==['--write']:
        save(path,data)
    elif not args:
        # Counterexample inputs are allowed to differ across SAT solvers.
        stored=json.loads(path.read_bytes())
        for k in ('archive','miters'):
            require(stored[k]==data[k],'different proof obligations')
