"""Attack the elaborated circuits directly, independently of archive hashes."""
from copy import deepcopy
import unittest
from zipfile import ZipFile

from pulse.data_model import model
from pulse import structure


def cells(obj, kind):
    module = 'classifier' if kind in ('rank', '$dff') else 'rank'
    return [c for c in obj['modules'][module]['cells'].values() if c['type'] == kind]


def con(obj, kind):
    return cells(obj, kind)[0]['connections']


class Structure(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with ZipFile(structure.ARCHIVE) as z:
            cls.data = z.read('optdigits-reduced.json')
        cls.centers = model()

    def corrupt(self, edit, expected):
        obj = structure.parse(self.data)
        edit(obj)
        with self.assertRaisesRegex(ValueError, expected):
            structure.verify(obj, self.centers, True)

    def test_archive_and_wrong_template_binding(self):
        reports = structure.replay()
        self.assertEqual({name: row['pixels'] for name, row in reports.items()},
                         {'optdigits-direct': 64, 'optdigits-reduced': 35,
                          'semeion-direct': 64, 'semeion-reduced': 60})
        obj = structure.parse(self.data)
        with self.assertRaisesRegex(ValueError, 'wrong pixel set'):
            structure.verify(obj, self.centers, False)
        with self.assertRaisesRegex(ValueError, 'template polarity'):
            structure.verify(obj, self.centers[::-1], True)
        with self.assertRaisesRegex(ValueError, 'duplicate JSON key'):
            structure.parse('{"type":"$add","type":"$mux"}')

    def test_flip_a_required_polarity(self):
        # Connect one adder leaf straight to x instead of its inverter.
        def bypass(obj):
            inv = con(obj, '$not')
            for add in cells(obj, '$add'):
                for port in ('A', 'B'):
                    bus = add['connections'][port]
                    if bus[0] == inv['Y'][0]:
                        bus[0] = inv['A'][0]
                        return
            self.fail('unconnected inverter')
        self.corrupt(bypass, 'template polarity')

    def test_pixel_duplication_and_inactive_pixel(self):
        def change(obj, duplicate):
            inputs = obj['modules']['rank']['ports']['x']['bits']
            for add in cells(obj, '$add'):
                ports = add['connections']
                if ports['A'][0] in inputs and ports['B'][0] in inputs:
                    ports['A'][0] = ports['B'][0] if duplicate else inputs[0]
                    return
            self.fail('missing direct leaves')
        self.corrupt(lambda obj: change(obj, True), 'duplicate or overflow')
        self.corrupt(lambda obj: change(obj, False), 'wrong pixel set')

    def test_swapped_indices_even_when_comparators_agree(self):
        def swap(obj):
            lt = next(t['connections'] for t in cells(obj, '$lt')
                      if all(p in ('0', '1') for p in t['connections']['A'][:4]))
            mux = next(t['connections'] for t in cells(obj, '$mux')
                       if t['connections']['S'] == lt['Y'])
            for pair in (mux, lt):
                pair['A'][:4], pair['B'][:4] = pair['B'][:4], pair['A'][:4]
        self.corrupt(swap, 'template polarity')

    def test_bad_width_signedness_edge_or_comparison(self):
        for kind, param in [('$lt', 'A_SIGNED'), ('$add', 'B_SIGNED'),
                            ('$add', 'Y_WIDTH'), ('$not', 'A_WIDTH'),
                            ('$mux', 'WIDTH'), ('$dff', 'CLK_POLARITY')]:
            with self.subTest(kind=kind, param=param):
                def mutate(obj):
                    params = cells(obj, kind)[0]['parameters']
                    params[param] = ('1'.zfill(32) if param.endswith('SIGNED') else
                                     '0' if kind == '$dff' else f'{6:032b}')
                self.corrupt(mutate, 'parameters')
        def reverse(obj):
            ports = con(obj, '$mux')
            ports['A'], ports['B'] = ports['B'], ports['A']
        self.corrupt(reverse, 'selector is not minimum')
        self.corrupt(lambda obj: con(obj, '$lt')['B'].reverse(), 'selector is not minimum')

    def test_ambiguous_drivers_and_unused_logic(self):
        def extra(obj):
            new = deepcopy(cells(obj, '$not')[0])
            new['connections']['Y'] = [999999]
            obj['modules']['rank']['cells']['extra'] = new
        self.corrupt(extra, 'unreached cells')
        def conflict(obj):
            gate = con(obj, '$not')
            gate['Y'] = gate['A']
        self.corrupt(conflict, 'multiple drivers')
        self.corrupt(lambda obj: cells(obj, '$not')[0].update(type='$neg'), 'unexpected primitive')
        self.corrupt(lambda obj: con(obj, '$add')['A'].__setitem__(0, 'x'), 'bad bus')
        self.corrupt(lambda obj: con(obj, '$add')['Y'].reverse(), 'driver|rewired output bus')

    def test_top_register_wiring(self):
        def dff(obj, width):
            return next(c['connections'] for c in cells(obj, '$dff')
                        if len(c['connections']['Q']) == width)
        self.corrupt(lambda obj: dff(obj, 64)['D'].reverse(), 'register boundary')
        self.corrupt(lambda obj: dff(obj, 4)['D'].reverse(), 'rewired output bus')
        self.corrupt(lambda obj: dff(obj, 4).update(CLK=['1']), 'register boundary')
        self.corrupt(lambda obj: dff(obj, 4)['Q'].reverse(), 'rewired output bus')
        self.corrupt(lambda obj: con(obj, 'rank')['x'].reverse(), 'rewired output bus')
        self.corrupt(lambda obj: obj['modules']['rank']['ports']['digit']['bits'].reverse(),
                     'rewired output bus')
