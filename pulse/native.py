"""Reproduce four service and design windows on the native CPU."""
import json
from pathlib import Path
import platform
from statistics import median
import struct

from pulse import oracle
from tools.record import require, sha


def _input(centroids, windows, services):
    require(len(windows) == len(services) == 4, 'expected four windows')
    require(len(centroids) == 10 and all(type(x) is int and 0 <= x < 2**64
                                       for x in centroids), 'ten 64-bit templates')
    out = bytearray(b'PULSE64\x01' + struct.pack('<10Q', *centroids))
    for window, service in zip(windows, services, strict=True):
        require(len(window) == 128 and len(service) == 32, 'native window lengths')
        for x, y in (*window, *service):
            require(type(x) is int and 0 <= x < 2**64 and type(y) is int and 0 <= y < 10,
                    'invalid native row')
        # Service labels never enter the native program.
        out.extend(struct.pack('<32Q', *(x for x, _ in service)))
        out.extend(struct.pack('<128Q', *(x for x, _ in window)))
        out.extend(y for _, y in window)
    require(len(out) == 5720, 'native layout')
    return out


def _check(result, centroids, windows, services):
    """Compute all reference predictions and scores outside measured time."""
    mask = 2**64 - 1
    expected = dict(masks=[], scores=[], predictions=[])
    for window, service in zip(windows, services, strict=True):
        expected['predictions'].append(oracle.predictions(service, centroids, mask))
        trials = oracle.candidates(window, centroids, mask)
        expected['scores'].append([s for _, s in trials])
        byte, _ = max(trials, key=lambda t: t[1])
        mask ^= 255 << (8 * byte)
        expected['masks'].append(mask)
    for key, value in expected.items():
        require(result[key] == value, f'native {key} differ from oracle')


def run(r, centroids, windows, services):
    """Return warm timings and check every output. r is a fresh tools.record.Run."""
    data = r.d / 'native.bin'
    with data.open('xb') as f:
        f.write(_input(centroids, windows, services))
    source = Path(__file__).with_name('native.c')
    exe = r.d / 'native'
    cpu = platform.machine().lower()
    flag = '-mcpu=native' if cpu in ('arm64', 'aarch64') else '-march=native'
    r.call('native-build', 'cc', '-std=c11', '-O3', flag, '-Wall', '-Wextra',
           '-Werror', source, '-o', exe, timeout=30)
    result = json.loads(r.call('native-time', exe, data, timeout=10))
    _check(result, centroids, windows, services)
    methods = result.pop('methods')
    names = {'direct', 'neon'} if cpu in ('arm64', 'aarch64') else {'direct'}
    require(methods.keys() == names and result['reps'] == 64, 'missing native method')
    timings = {}
    for name, values in methods.items():
        require(len(values) == 15 and all(type(t) is int and t > 0 for t in values),
                'missing native timing')
        timings[name] = dict(batch_ns=values, median_s=median(values)/result['reps']/1e9)
    method = min(timings, key=lambda m: timings[m]['median_s'])
    return dict(**result, method=method, methods=timings, **timings[method],
                source_sha256=sha(source), input_sha256=sha(data), cpu=cpu)
