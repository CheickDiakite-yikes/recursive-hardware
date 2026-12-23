"""Pack a compact offline reading and verification kit from a committed tree."""
import argparse
import hashlib
import json
from pathlib import Path
import posixpath
import re
import subprocess
import sys
import tempfile
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from tools.replay_reports import TARGETS

FILES = """
flagship/STUDIES.md flagship/certificate.py flagship/delivery.py flagship/delivery.html.in
flagship/delivery.html flagship/figure.html journal/RETURN.md journal/RETURN_PLAN.md
journal/returns.py journal/return_check.py journal/returns.json journal/longer/results.json
journal/device/results.json journal/prices/results.json journal/lookahead/check.py
journal/lookahead/README.md output/journal/evidence.zip bridge/CUT_BOUND.md
bridge/HARD.md bridge/PROOF.md bridge/hardened.json bridge/cut_bound.py
tests/test_returns.py tests/test_cut_bound.py tools/record.py
edgepulse/fonts/LICENSE.md
""".split()

WINDOWS = ['journal/windows/'+name for name in """
PLAN.md README.md BOX.md PARTIAL.md freeze.json box.py pressure.py pressure.json
partial.py decision.py decision.json results.json
""".split()] + ['tests/test_partial.py', 'tests/test_price_box.py']

CHECK = '''"""Verify the extracted records, then check both arguments. Python 3.10+."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parent
index = json.loads((root/'files.json').read_bytes())
for f, digest in index['sha256'].items():
    if hashlib.sha256((root/f).read_bytes()).hexdigest()!=digest:
        raise SystemExit('Changed file: '+f)
print('Verified',len(index['sha256']),'files from',index['commit'],flush=True)
for module in ('journal.returns','journal.return_check','flagship.delivery',
               'flagship.certificate','bridge.cut_bound',
               'unittest discover -s tests -v'):
    subprocess.run([sys.executable,'-B','-S','-m',*module.split()],cwd=root,check=True)
'''


def contents(head):
    base = 'https://github.com/CheickDiakite-yikes/recursive-hardware'
    current=subprocess.run(['git','cat-file','-e',head+':journal/windows/pressure.json'],
                           stderr=subprocess.DEVNULL).returncode==0
    files = {f:subprocess.check_output(['git','show',head+':'+f])
             for f in FILES + (WINDOWS if current else []) + ['output/pdf/'+k+'.pdf' for k in TARGETS]}
    joint='journal/windows/JOINT.md' in subprocess.check_output(
        ['git','ls-tree','--name-only','-r',head,'journal/windows/JOINT.md'],text=True)
    pause=subprocess.run(['git','cat-file','-e',head+':flagship/pause.html'],
                         stderr=subprocess.DEVNULL).returncode==0
    if pause:
        for f in ['flagship/pause.py','flagship/pause.html.in','flagship/pause.html']:
            files[f]=subprocess.check_output(['git','show',head+':'+f])
    if joint:
        for f in ['journal/windows/'+x for x in ('JOINT.md','joint.py','joint.json')]+['tests/test_joint.py']:
            files[f]=subprocess.check_output(['git','show',head+':'+f])
    for name,raw in files.items():
        if not name.endswith('.md'):
            continue
        def link(m):
            url=m[1]
            if url.startswith(('#','https://','http://')):
                return m[0]
            path=posixpath.normpath(posixpath.join(posixpath.dirname(name),url))
            if path.split('#')[0] in files:
                return m[0]
            return ']('+base+'/blob/'+head+'/'+path+')'
        files[name] = re.sub(r'\]\(([^()\s]+)\)',link,raw.decode()).encode()
    check=CHECK
    if current:
        checks="".join(f"'journal.windows.{m}',\n               "
                       for m in ['decision','partial','box','pressure']+(['joint'] if joint else []))
        if pause:
            checks+="'flagship.pause',\n               "
        check=check.replace("'unittest",checks+"'unittest")
    files['check.py']=check.encode()
    files['START HERE.txt']=f"""Can a processor help design its own successor?

Open output/pdf/successor-full.pdf first. The fourteen original studies
are listed in flagship/STUDIES.md. The focused paper is output/pdf/when.pdf.
They share data. Only the full paper includes the latest two proofs.

Try flagship/delivery.html in a browser. Choose One delivery, Split in half
and Split, two returns. The drawings and circuits stay the same. Why does
the first decision change? See journal/RETURN.md for the calculations.
The separate printing argument is in bridge/CUT_BOUND.md.

To check the new calculations offline, extract the whole folder and run

    python3 -B check.py

Use Python 3.10 or later. No packages or network are required. Check the
archive against a trusted external digest before running code. The file
inventory detects accidental changes, it does not authenticate the archive.

This small kit includes the timing records, prices and graph needed for
these two calculations. It does not regenerate device logs or run the
full historical audits. Some links in the papers and notes point to the
online source. For all files, software credits, input provenance and
the original commands, see

{base}/tree/{head}
""".encode()
    if current:
        guide=files['START HERE.txt'].decode()
        guide=guide[:guide.index('They share data.')]+"""They share data. The full paper includes the follow-up on new drawings.

Open flagship/delivery.html locally. Select New drawings and open
See each comparison. Find Optical 3 · Set 1 for the page 25 example. Keep
50,000 batches now and 100,000 at each later break. Compare zero, one
and two temporary returns. Page 25 explains why the winner changes twice.
Pages 26 to 28 show where the result breaks. See journal/windows/README.md
for the proof and calculations. The separate printing proof is in
bridge/CUT_BOUND.md.

"""+guide[guide.index('To check the new calculations'):]
        if pause:
            guide=guide.replace('To check the new calculations',
                'Open flagship/pause.html for page 28. Compare each delay alone and both together.\n\nTo check the new calculations')
        files['START HERE.txt']=guide.replace('these two calculations','these calculations').encode()
    index=dict(commit=head,sha256={f:hashlib.sha256(b).hexdigest() for f,b in files.items()})
    files['files.json']=(json.dumps(index,sort_keys=True,indent=2)+'\n').encode()
    return files


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    parser.add_argument('--revision',default='HEAD')
    args=parser.parse_args()
    head=subprocess.check_output(['git','rev-parse','--verify','--end-of-options',
                                  args.revision+'^{commit}'],text=True).strip()
    files=contents(head)
    with tempfile.TemporaryDirectory(dir=args.destination.parent) as scratch:
        test=Path(scratch)/'kit.zip'
        with ZipFile(test,'x') as z:
            for name in sorted(files):
                info=ZipInfo(name)
                info.external_attr=0o100644 << 16
                z.writestr(info,files[name],compress_type=ZIP_DEFLATED,compresslevel=9)
        extracted=Path(scratch)/'extracted'
        with ZipFile(test) as z:
            z.extractall(extracted)
        subprocess.run([sys.executable,'-B','-E','-S','check.py'],cwd=extracted,check=True,timeout=120)
        # A corrupt input must be rejected before the first calculation.
        (extracted/'journal/returns.json').write_bytes(b'{}')
        bad=subprocess.run([sys.executable,'-B','-E','-S','check.py'],cwd=extracted,
                           capture_output=True,timeout=10)
        if bad.returncode!=1 or b'Changed file: journal/returns.json' not in bad.stderr:
            raise ValueError('failed to reject a changed record')
        data=test.read_bytes()
        with args.destination.open('xb') as dest:
            dest.write(data)
        print(len(data),hashlib.sha256(data).hexdigest(),args.destination)


if __name__=='__main__':
    main()
