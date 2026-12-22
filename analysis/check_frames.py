"""Check tagged costs with the pinned C++ enumerator in a temporary directory."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tempfile

from .frames import ROOT, inputs, optimize, require


def source():
    # Keep the paper's historical code and recorded hashes intact. Only the
    # leaf prices, reference price, initial price and sentinel change.
    name = 'eighth/enumerate.cpp'
    raw = (ROOT/name).read_bytes()
    hashes = json.loads((ROOT/'eighth/receipts/hashes.json').read_bytes())
    require(sha256(raw).hexdigest() == hashes[name], 'enumerator revision')
    code = raw.decode()
    for old, new in [
        ('++length;', 'length += end-a==1 ? 9 : 4;'),
        ('(length-1)*x.copies', '(length-4)*x.copies'),
        ('best={4*n+1,k+1};', 'best={36*n+1,k+1};'),
        ('c.visit(0,c.k,0,4*n);', 'c.visit(0,c.k,0,36*n);'),
    ]:
        require(code.count(old) == 1, old)
        code = code.replace(old, new)
    return code


def check():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/'tagged.cpp'
        path.write_text(source())
        exe = Path(tmp)/'tagged'
        subprocess.run(['c++', '-std=c++17', '-O3', '-Wall', '-Wextra', '-Werror',
                        str(path), '-o', str(exe)], check=True, timeout=60)
        data = ''.join(f'{key[1]} {key[2]} ' + ' '.join(w.hex() for w in block) + '\n'
                       for key, block in inputs())
        result = subprocess.run([str(exe)], input=data, text=True, stdout=subprocess.PIPE,
                                check=True, timeout=180)
    cases = subsets = 0
    for line, (key, block) in zip(result.stdout.splitlines(), inputs(), strict=True):
        price, _, count, *_ = map(int, line.split())
        require(optimize(block, key[2])[0] == price, key)
        cases += 1
        subsets += count
    require(cases == 12616 and subsets == 192786831, 'incomplete enumeration')
    print(cases, 'tagged optima agree across', subsets, 'shared subsets')


if __name__ == '__main__':
    check()
