"""Recreate every timed design and adversarial control in a fresh run tree."""
import json
from pathlib import Path
import re
import subprocess
import sys
from tools.record import require,sha
from . import audit, fault, race, serial_run


def module(name,*args):
    # Child simulations and tool commands have their own per-command limits.
    subprocess.run([sys.executable,'-B','-m','edgepulse.'+name,*map(str,args)],
                   check=True,timeout=3600)


def rebuild(tag):
    require(re.fullmatch('[a-zA-Z0-9_-]{1,50}',tag),'run name')
    out = Path('runs')/('edge-rebuild-'+tag)
    out.mkdir(exist_ok=True,parents=True)
    # Only complete bundles are reused. All source hashes and decisions
    # are verified again before an existing result can enter the comparison.
    board = out/'boards'
    module('run',out/'pilot','pilot')
    module('run',board,'optical','semeion','zero')
    host = out/'host/result.json'
    if not host.exists():
        module('native',host.parent)
    module('native','--check',host)
    primary = out/'edge-out'
    if not (primary/'results.json').exists():
        module('audit',board,primary,host)
    else:
        require(audit.compute(primary/'evidence.zip',host)==json.loads(
            (primary/'results.json').read_bytes()),'primary replay')
    if not (out/'race/race.zip').exists():
        module('race','--run',out/'race','--original',board)
    race.review(out/'race/race.zip')
    module('paired','run',out/'paired',board)
    if not (out/'paired.zip').exists():
        module('paired','pack',out/'paired',out/'paired.zip')
    from .paired import replay
    replay(out/'paired.zip',primary/'evidence.zip')
    serial = out/'serial/serial.zip'
    if not serial.exists():
        module('serial_run',serial.parent)
    serial_run.review(serial)
    rec = json.loads((out/'serial/serial/complete.json').read_bytes())
    exe = out/'serial/serial'/rec['attempt']/'obj/Vsystem'
    if not (out/'fault/fault.zip').exists():
        module('fault','--run',out/'fault','--board',serial,'--exe',exe)
    fault.review(out/'fault/fault.zip',serial)
    module('repeat',out,out,out/'repeat.json')
    print('Reproduction:',out,sha(out/'repeat.json'))


if __name__=='__main__':
    rebuild(sys.argv[1])
