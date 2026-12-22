"""Verify the typeset evidence against source rows with Poppler. Read-only."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from eighth.reprice import HERE, need
from eighth.ties import inputs
from eighth.witness import expand


def readback():
    path = HERE.parent/'output/pdf/eighth.pdf'
    bundle = Path(__file__).parent/'30a4832'
    content = subprocess.check_output(['pdftotext','-layout',path,'-'],timeout=15)
    pages = [' '.join(p.split()) for p in content.decode().split('\f') if p.strip()]
    need(len(pages)==15,'page count')
    for n,page in enumerate(pages,1):
        need(page.endswith(f'{n:02d} / 15'), 'footer')
    for num,key in [(7,75),(12,129)]:
        block = next(b for k,b in inputs() if k==['mem_ctrl',32,8,key])
        need(' '.join(w.hex() for w in block) in pages[num-1], 'circuit data')
    count = 0
    for route in json.loads((HERE/'examples.json').read_bytes())[-1]['paths']:
        for step,bill in zip(route['steps'].split(),route['bills'][1:],strict=True):
            a,b = [expand(x) or '-' for x in step.split('/')]
            need(f'{a} / {b} {bill}' in pages[7], 'priced move')
            count += 1
    need(count==27, 'route lengths')
    lines = (bundle/'alone.out').read_text().splitlines()
    need(len(lines)==5, 'missing checker output')
    for line in lines:
        need(' '.join(f'{int(w):,}' for w in line.split()) in pages[9], 'proof row')
    hashes = (bundle/'digests.out').read_text().splitlines()
    need(len(hashes)==4 and sha256(path.read_bytes()).hexdigest()==hashes[0].split()[0], 'PDF hash')
    for line in hashes[1:]:
        digest,filename = line.split()
        need(f'{filename} {digest}' in pages[14],'attachment digest')
    print('Matched the final PDF, 15 footers, 64 circuit words, 27 priced moves, '
          'five proof rows and three attachment digests.')


if __name__=='__main__':
    readback()
