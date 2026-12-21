"""Use a single hypothetical CABGA381 pinout throughout. Never flash this onto a board."""
from pathlib import Path
import json

db=json.loads(Path('.local/oss-cad-suite/share/trellis/database/ECP5/LFE5U-25F/iodb.json').read_text())
def location(x):return x['row'],x['col'],x['pio']
metadata={location(x):x for x in db['pio_metadata']}
pins={k:metadata[location(v)] for k,v in db['packages']['CABGA381'].items()}
clock=next(k for k,v in pins.items() if v.get('function','').startswith('PCLKT'))
ports=['clk','resetn','load','trap']
for key,width in [('index',13),('data',32),('mode',3),('event_id',4),('payload',32)]:
    ports.extend(f'{key}[{i}]' for i in range(width))
choices=[clock]+[p for p in sorted(pins) if 'function' not in pins[p]]
assert len(choices)>=len(ports)==88
Path('rewire/shared.lpf').write_text(''.join(f'LOCATE COMP "{key}" SITE "{pin}";\nIOBUF PORT "{key}" IO_TYPE=LVCMOS33;\n' for key,pin in zip(ports,choices)))
