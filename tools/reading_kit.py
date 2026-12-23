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
    files = {f:subprocess.check_output(['git','show',head+':'+f])
             for f in FILES + ['output/pdf/'+k+'.pdf' for k in TARGETS]}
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
    files['check.py']=CHECK.encode()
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
