"""Regenerate the local interactive illustration from the checked example."""
import json,sys
from pathlib import Path
from tools.record import require

folder=Path('turning')
records=json.loads((folder/'boxes.json').read_text())
subset={'trades':records['path'],'limits':records['square']['by_shared']}
source=(folder/'desk.template.html').read_text()
require(source.count('/*DATA*/')==1,'missing data slot')
rendered=source.replace('/*DATA*/',json.dumps(subset,separators=(',',':')))
out=folder/'desk.html'
if '--write' in sys.argv:out.write_text(rendered)
require(out.read_text()==rendered,'stale print desk')
print('Sixteen-trade illustration agrees with the census')
