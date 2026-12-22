"""Check four pre-mapping Yosys designs by induction over the actual wires."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo
import argparse
import json
import subprocess

HERE = Path(__file__).parent
ARCHIVE = HERE / 'structure.zip'
SOURCES = {'optdigits': 'receipts.zip', 'semeion': 'transfer.zip'}
SCRIPT = 'read_verilog classifier.v; hierarchy -top classifier; proc; opt_clean; write_json proof.json'
CMD = ['yosys', '-q', '-p', SCRIPT]


def need(ok, message):
    if not ok:
        raise ValueError(message)


def unique(items):
    obj = dict(items)
    need(len(obj) == len(items), 'duplicate JSON key')
    return obj


def parse(data):
    return json.loads(data, object_pairs_hook=unique)


def encode(data):
    return (json.dumps(data, sort_keys=True, separators=(',', ':')) + '\n').encode()


def wire(bit):
    return type(bit) is int and bit >= 2


def schema(kind, params):
    if kind in ('$lt', '$add', '$not'):
        w, y = {'$lt': (11, 1), '$add': (7, 7), '$not': (1, 1)}[kind]
        ports = {'A': w} if kind == '$not' else {'A': w, 'B': w}
        widths = {port+'_WIDTH': w for port in ports}
        widths.update({port+'_SIGNED': 0 for port in ports}, Y_WIDTH=y)
        return ports, 'Y', y, widths
    if kind == '$mux':
        return {'A': 11, 'B': 11, 'S': 1}, 'Y', 11, {'WIDTH': 11}
    if kind == '$dff':
        width = 64 if params.get('WIDTH') == f'{64:032b}' else 4
        return {'CLK': 1, 'D': width}, 'Q', width, {'WIDTH': width, 'CLK_POLARITY': 1}
    need(kind == 'rank', 'unsupported cell')
    return {'x': 64}, 'digit', 4, {}


class Graph:
    """Validate each primitive, then index its unique driver for each wire."""

    def __init__(self, module, top):
        need(set(module) == {'ports', 'cells', 'attributes', 'netnames'}, 'module fields')
        need(set(module['attributes']) <= {'top', 'src'}, 'module attributes')
        for net in module['netnames'].values():
            need(set(net) == {'bits', 'attributes', 'hide_name'} and
                 set(net['attributes']) <= {'src'}, 'unsupported wire attributes')
        spec = {'clk': 1, 'pixels': 64} if top else {'x': 64}
        spec['digit'] = 4
        need(module['ports'].keys() == spec.keys(), 'external interface')
        self.ports = {}
        drivers = {}
        for name, width in spec.items():
            port = module['ports'][name]
            direction = 'output' if name == 'digit' else 'input'
            need(set(port) == {'bits', 'direction'} and port['direction'] == direction,
                 'port direction or indexing')
            bits = port['bits']
            need(type(bits) is list and len(bits) == width and all(map(wire, bits)), 'port bits')
            self.ports[name] = bits
            if direction == 'input':
                for bit in bits:
                    need(bit not in drivers, 'aliased input')
                    drivers[bit] = None

        self.cells = module['cells']
        self.used = set()
        self.drivers = drivers
        allowed = {'$dff', 'rank'} if top else {'$not', '$add', '$lt', '$mux'}
        for name, cell in self.cells.items():
            need(set(cell) == {'type', 'port_directions', 'connections', 'attributes',
                               'parameters', 'hide_name'}, 'cell fields')
            need(set(cell['attributes']) <= {'src', 'module_not_derived'}, 'cell attributes')
            kind, params = cell['type'], cell['parameters']
            need(kind in allowed, 'unexpected primitive')
            inputs, out, width, values = schema(kind, params)
            expected = {k: str(v) if k == 'CLK_POLARITY' else f'{v:032b}'
                        for k, v in values.items()}
            need(params == expected, f'{kind} parameters')
            con = cell['connections']
            lengths = {**inputs, out: width}
            dirs = {p: 'output' if p == out else 'input' for p in lengths}
            need(con.keys() == lengths.keys() and cell['port_directions'] == dirs, 'cell ports')
            for port, size in lengths.items():
                bits = con[port]
                need(type(bits) is list and len(bits) == size and
                     all(wire(v) or v in ('0', '1') for v in bits), 'bad bus')
            for bit in con[out]:
                need(wire(bit) and bit not in drivers, 'constant or multiple drivers')
                drivers[bit] = (name, kind, con, out)

    def take(self, bus, kind, low=False):
        driver = self.drivers.get(bus[0])
        need(driver is not None and driver[1] == kind, f'missing {kind} driver')
        name, _, con, out = driver
        need(bus == (con[out][:4] if low else con[out]), 'rewired output bus')
        need(name not in self.used, 'shared subtree or cycle')
        self.used.add(name)
        return con

    def complete(self):
        need(len(self.used) == len(self.cells), 'unreached cells')


def verify(design, centers, reduced):
    """Verify one elaborated design, independently of the RTL generator."""
    need(type(reduced) is bool and len(centers) == 10 and all(
        type(c) is int and 0 <= c < 2**64 for c in centers), 'model')
    need(set(design) == {'creator', 'modules'} and
         set(design['modules']) == {'classifier', 'rank'}, 'unexpected modules')
    top = Graph(design['modules']['classifier'], True)
    output = top.take(top.ports['digit'], '$dff')
    instance = top.take(output['D'], 'rank')
    sample = top.take(instance['x'], '$dff')
    need(output['CLK'] == sample['CLK'] == top.ports['clk'] and
         sample['D'] == top.ports['pixels'], 'register boundary')
    top.complete()

    g = Graph(design['modules']['rank'], False)
    pixels = {bit: i for i, bit in enumerate(g.ports['x'])}
    active = {i for i in range(64) if not reduced or
              len({(center >> i) & 1 for center in centers}) > 1}

    def terms(bus, center):
        if bus[1:] == ['0']*6:
            source = bus[0]
            invert = source not in pixels
            if invert:
                source = g.take([source], '$not')['A'][0]
            need(source in pixels, 'term not from pixel')
            i = pixels[source]
            need(((center >> i) & 1) == invert, 'template polarity')
            return {i}
        add = g.take(bus, '$add')
        left, right = terms(add['A'], center), terms(add['B'], center)
        need(left.isdisjoint(right) and len(left) + len(right) < 128, 'duplicate or overflow')
        return left | right

    def tournament(bus, root=False):
        if not root and all(bit in ('0', '1') for bit in bus[:4]):
            label = int(''.join(bus[:4][::-1]), 2)
            need(label < 10, 'class index')
            need(terms(bus[4:], centers[label]) == active, 'wrong pixel set')
            return {label}
        mux = g.take(bus, '$mux', low=root)
        lt = g.take(mux['S'], '$lt')
        need(lt['A'] == mux['B'] and lt['B'] == mux['A'], 'selector is not minimum')
        left, right = tournament(mux['A']), tournament(mux['B'])
        need(left.isdisjoint(right), 'duplicate label')
        return left | right

    need(tournament(g.ports['digit'], True) == set(range(10)), 'missing label')
    g.complete()
    return dict(pixels=len(active), rank=dict(Counter(c['type'] for c in g.cells.values())),
                positive_edge_register_bits=68)


def inputs():
    from .data_model import model
    from .transfer import partition
    for dataset, centers in [('optdigits', model()), ('semeion', partition()[1])]:
        with ZipFile(HERE / SOURCES[dataset]) as bundle:
            for variant in ('direct', 'reduced'):
                name = variant + '/classifier.v'
                need(bundle.namelist().count(name) == 1, 'source ambiguity')
                yield dataset + '-' + variant, centers, variant == 'reduced', bundle.read(name)


def record(rtl, net, centers, reduced):
    report = verify(parse(net), centers, reduced)
    return dict(report, rtl_sha256=sha256(rtl).hexdigest(), json_sha256=sha256(net).hexdigest(),
                centers=[f'{x:016x}' for x in centers])


def write(root):
    root.mkdir(parents=True, exist_ok=False)
    files, reports = {}, {}
    for key, centers, reduced, rtl in inputs():
        d = root / key
        d.mkdir()
        (d / 'classifier.v').write_bytes(rtl)
        result = subprocess.run(CMD, cwd=d, capture_output=True, timeout=30)
        (d / 'stdout').write_bytes(result.stdout)
        (d / 'stderr').write_bytes(result.stderr)
        result.check_returncode()
        need(not result.stderr and not result.stdout, 'unexpected frontend output')
        raw = (d / 'proof.json').read_bytes()
        obj = parse(raw)
        # The compiler build path occurs in Yosys's creator string.
        obj['creator'] = obj['creator'].split(',', 1)[0] + ')'
        net = encode(obj)
        need(b'/Users/' not in net and b'/usr/' not in net, 'local paths')
        files[key + '.json'] = net
        reports[key] = record(rtl, net, centers, reduced)
    files['manifest.json'] = encode(dict(command=CMD, designs=reports))
    out = root / 'structure.zip'
    with ZipFile(out, 'x') as z:
        for name, data in sorted(files.items()):
            z.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED, compresslevel=9)
    return out


def replay(archive=ARCHIVE):
    reports = {}
    with ZipFile(archive) as z:
        for key, centers, reduced, rtl in inputs():
            net = z.read(key + '.json')
            reports[key] = record(rtl, net, centers, reduced)
        expected = ['manifest.json'] + [key+'.json' for key in reports]
        need(sorted(z.namelist()) == sorted(expected), 'archive inventory')
        need(z.read('manifest.json') == encode(dict(command=CMD, designs=reports)), 'manifest')
    return reports


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rebuild', type=Path, help='fresh output directory')
    args = p.parse_args()
    if args.rebuild:
        new = replay(write(args.rebuild))
        need(new == replay(), 'frontend output differs from archived netlists')
    for key, result in replay().items():
        print(key, result['pixels'], 'pixels', result['rank'], 'verified')


if __name__ == '__main__':
    main()
