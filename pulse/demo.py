"""Build an offline inference playground from a completed Pulse report."""
import base64
from io import BytesIO
import json
import math
from pathlib import Path
import re
from zipfile import ZipInfo, ZipFile

from tools.record import require


def _word(value):
    require(isinstance(value, str) and re.fullmatch('[0-9a-f]{16}', value), 'expected hex64')
    return int(value, 16)


def _count(value, cap):
    require(type(value) is int and 0 <= value <= cap, 'out of range count')


def _measure(value):
    require(type(value) in (int, float) and math.isfinite(value) and value > 0,
            'expected a positive measurement')


def _validate(data):
    """Fail on partial tables, stale masks and scores that contradict the replay."""
    require(len(data['centers']) == 10 and len(data['samples']) >= 12, 'examples or templates')
    centers = [_word(center) for center in data['centers']]
    for word, label in data['samples']:
        _word(word)
        _count(label, 9)
    require(re.fullmatch('[0-9a-f]{64}', data['fork']), 'checkpoint digest')
    require(isinstance(data['fault'], str) and data['fault'].strip(), 'missing fault result')
    stages = data['stages']
    require(len(stages) == 5, 'incomplete history')
    mask = (1 << 64) - 1
    for index, stage in enumerate(stages):
        require(_word(stage['mask']) == mask, 'mask disagrees with winning row')
        _count(stage['test'], 1797)
        _count(stage['valid'], 152)
        _measure(stage['mhz'])
        _count(stage['comb'], 2400)
        require(stage['comb'] > 0, 'missing circuit')
        scores = stage['scores']
        if index == 4:
            require(scores == [] and stage['cycles'] is None, 'unexpected fifth search')
            continue
        for arm in ('static', 'live', 'software', 'generic'):
            cycles = stage['cycles'][arm]
            _count(cycles, 10_000_000)
            require(cycles > 0, 'missing cycle count')
        for row, correct in scores:
            _count(row, 7)
            _count(correct, 128)
        require(sorted(row for row, _ in scores) == [i for i in range(8) if mask >> (8*i) & 1],
                'missing or duplicate row')
        _, removed = min((-correct, row) for row, correct in scores)
        mask ^= 255 << (8 * removed)
    costs = data['costs']
    for name in ('live', 'static', 'native'):
        _measure(costs[name])
    _count(costs['full_test'], 1797)
    _count(costs['oneshot_test'], 1797)
    require(costs['full_test'] == stages[0]['test'], 'baseline disagreement')
    one = _word(costs['oneshot']).to_bytes(8, 'little')
    require(one.count(255) == 4 and one.count(0) == 4, 'one-shot mask')
    if 'exact' in data:
        exact = data['exact']
        keep = 0
        for center in centers:
            keep |= center ^ centers[0]
        require(keep and _word(exact['mask']) == keep, 'wrong support')
        for field in ('test', 'valid'):
            _count(exact[field], 1797 if field == 'test' else 152)
            require(exact[field] == stages[0][field], 'changed result on exact pass')
        _measure(exact['mhz'])
        _count(exact['comb'], 2400)
        require(exact['comb'] and exact['scores'] == [] and exact['cycles'] is None,
                'separate support pass')


def kit(archive):
    """Only verified source files. Deliberately exclude device-specific images."""
    base = Path(__file__).parent
    files = {'reference.v':archive.data['direct']['classifier.v'],
             'classifier.v':archive.data['reduced']['classifier.v'],
             'live_pcpi.v':archive.data['live']['extension.v'],
             'static_pcpi.v':archive.data['fixed-7c7c7c7c3c3c343c']['extension.v'],
             'check.v':archive.data['reduced']['bench.v'],
             'rows.hex':archive.data['reduced']['rows.hex'],
             'certificate.json':(base/'support.json').read_bytes(),
             'DATA.md':(base/'data/README.md').read_bytes(),
             'CC-BY-4.0.txt':(base/'data/CC-BY-4.0.txt').read_bytes(),
             'README.txt':(base/'KIT.txt').read_bytes()}
    data = BytesIO()
    with ZipFile(data,'w') as z:
        for name,raw in files.items():
            z.writestr(ZipInfo(name),raw)
    return data.getvalue()


def render(report: dict, download=b'') -> str:
    _validate(report)
    # Treat the evidence as text, including any diagnostic produced by a tool.
    data = json.dumps(report, sort_keys=True, ensure_ascii=True, allow_nan=False, separators=(',', ':'))
    data = data.replace('<', r'\u003c').replace('>', r'\u003e').replace('&', r'\u0026')
    template = Path(__file__).with_name('studio.html.in').read_text(encoding='utf-8')
    require(template.count('@@REPORT@@') == 1, 'report insertion point')
    return template.replace('@@KIT@@',base64.b64encode(download).decode()).replace('@@REPORT@@', data)
