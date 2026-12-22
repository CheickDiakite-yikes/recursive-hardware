"""Time complete four-window histories, or verify an archived result.json.

python3 -B -m edgepulse.native runs/edge-native
python3 -B -m edgepulse.native --check runs/edge-native/result.json

The timer encloses computation on resident binary inputs. Host command wall
time includes start-up, warm-up, repeated batches, file I/O and printing.
One host, no affinity or frequency lock. Repetitions are timing samples of
the same history. They provide no further independent examples.
"""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import platform
from statistics import median

from pulse.native import _input as pulse_input
from tools.record import Run, require, save, sha
from . import oracle


def image(centers, windows, services):
    # Reuse Pulse's input validation and layout. No service labels.
    return b'EDGEP64\x01' + pulse_input(centers, windows, services)[8:]


def _check(trace, centers, windows, services):
    mask = 0
    expected = dict(choices=[], masks=[], predictions=[], scores=[])
    for w, s in zip(windows, services, strict=True):
        expected['predictions'].append(oracle.predictions(s, centers, mask))
        scores = oracle.scores(w, centers, mask)
        expected['scores'].append([scores[k] for k in sorted(scores)])
        winner = min(scores, key=lambda k: (-scores[k], k))
        mask |= 1 << winner
        expected['choices'].append(winner)
        expected['masks'].append(mask)
    for key, values in expected.items():
        # Comparing serialized lists also distinguishes 0 from false.
        require(json.dumps(trace[key]) == json.dumps(values), 'native mismatch in '+key)


def summarize(trace, cpu, centers, windows, services):
    _check(trace, centers, windows, services)
    require(set(trace) == {'reps', 'batch_ns', 'predictions', 'masks', 'choices', 'scores'}
            and type(trace['reps']) is int and trace['reps'] == 64, 'native format')
    names = {'scalar', 'empty'}
    if cpu in ('aarch64', 'arm64'):
        names.add('neon')
    require(set(trace['batch_ns']) == names, 'missing method')
    seconds = {}
    for name, times in trace['batch_ns'].items():
        require(type(times) is list and len(times) == 16 and all(
                type(t) is int and (t > 0 or (name == 'empty' and t == 0)) for t in times),
                'invalid batch times')
        seconds[name] = median(times) / trace['reps'] / 1e9
    method = min(names - {'empty'}, key=lambda m: (seconds[m], m))
    return dict(trace=trace, input_sha256=sha256(image(centers, windows, services)).hexdigest(),
                method=method, median_s=seconds[method], per_history_medians_s=seconds)


def build(r):
    cpu = platform.machine().lower()
    flag = '-mcpu=native' if cpu in ('arm64', 'aarch64') else '-march=native'
    flags = ['-std=c11', '-O3', flag, '-Wall', '-Wextra', '-Werror']
    version = r.call('compiler', 'cc', '--version', timeout=10).splitlines()[0]
    r.call('build', 'cc', *flags, 'edgepulse/native.c', '-o', r.d/'native', timeout=30)
    return dict(cpu=cpu, platform=platform.platform(), compiler=version, flags=flags,
                executable_sha256=sha(r.d/'native'))


def replay(r, host, name, centers, windows, services):
    path = r.d/(name+'.bin')
    with path.open('xb') as f:
        f.write(image(centers, windows, services))
    trace = json.loads(r.call(name, r.d/'native', path, timeout=10))
    return summarize(trace, host['cpu'], centers, windows, services)


def _sources():
    return {path: sha(path) for path in (
        'edgepulse/native.c', 'edgepulse/native.py', 'edgepulse/oracle.py',
        'edgepulse/lock.json', 'pulse/native.py', 'tools/record.py')}


def _datasets():
    from pulse import data_model, split, transfer
    lock = json.loads(Path('edgepulse/lock.json').read_bytes())
    for path, digest in lock['inputs'].items():
        if path.startswith('pulse/') and '.tes.' not in path:
            require(sha(path) == digest, 'changed native input '+path)
    pilot, service, _ = split.partition(pilot=True)
    centers = data_model.model()
    yield 'pilot', (centers, pilot, service)
    require(split.fingerprint() == lock['split'], 'development split changed')
    windows, service, _ = split.partition()
    yield 'optical', (centers, windows, service)
    _, centers, windows, service, _, _ = transfer.partition()
    yield 'semeion', (centers, windows, service)


def run(path):
    r = Run(path)
    result = dict(host=build(r), sources=_sources())
    for name, args in _datasets():
        result[name] = replay(r, result['host'], name, *args)
    result['commands'] = [json.loads(line) for line in (r.d/'events.jsonl').read_text().splitlines()]
    save(r.d/'result.json', result)
    return result


def check(result):
    """Validate archived outputs and summaries. No timing can be re-observed offline."""
    require(result['sources'] == _sources(), 'native sources changed')
    commands = result['commands']
    require([e['stage'] for e in commands] == ['compiler', 'build', 'pilot', 'optical', 'semeion']
            and all(e['exit'] == 0 and not e.get('timeout') and e['wall_s'] > 0
                    and e['peak_rss_bytes'] > 0 for e in commands), 'native command log')
    for (name, args), event in zip(_datasets(), commands[2:], strict=True):
        trace = result[name]['trace']
        # save() sorts keys, so reconstruct the fields in the C printer's order.
        ordered = {k: trace[k] for k in ('reps', 'batch_ns', 'choices', 'masks', 'predictions', 'scores')}
        ordered['batch_ns'] = {m: trace['batch_ns'][m] for m in ('scalar', 'neon', 'empty')
                               if m in trace['batch_ns']}
        printed = json.dumps(ordered, separators=(',', ':'))+'\n'
        require(sha256(printed.encode()).hexdigest() == event['stdout_sha'], 'native stdout changed')
        expected = summarize(trace, result['host']['cpu'], *args)
        require(result[name] == expected, 'native summary changed')


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument('path', type=Path, help='fresh run directory or result.json with --check')
    p.add_argument('--check', action='store_true')
    args = p.parse_args()
    result = json.loads(args.path.read_bytes()) if args.check else run(args.path)
    check(result)
    for name in ('optical', 'semeion'):
        row = result[name]
        print(name, row['trace']['choices'], row['method'], row['median_s'], 's / warm history')


if __name__ == '__main__':
    main()
