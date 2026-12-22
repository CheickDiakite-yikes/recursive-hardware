"""Localize each marginal saving in the two archived wired programs.

The parent instruction starts one comparison per (drawing, digit). Compare
the same search with its preceding circuit and its newest circuit. The
preceding circuit has exactly one additional count before the candidates.
All offsets start at the search marker. These are paired traces from two
processors, not instructions timed in isolation or independent trials.
"""
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from pulse.check import segments
from pulse.receipts import digest
from tools.record import require, save, sha
from . import check, paired
from .run import key_for, scenario

ROOT = Path('edgepulse')
SUMMARY = ROOT/'ticks.json'
COMPARISON = ROOT/'comparison.json'
PROGRAMS = {'original': ('evidence.zip', check.verify), 'paired': ('paired.zip', paired.verify)}
N = 128 * 10


def window(text, g, previous):
    """Extract arm 0 between tags 8 (search start) and 5 (winning mask)."""
    require(type(g) is int and 1 <= g <= 3, 'generation')
    log = segments(text)
    require(set(log) == {7, 0, 1, 2, 4} and log[1] == log[4], 'arms or sham')
    events, calls, _ = log[0]
    tags = [3] + [2]*32 + [8] + [4]*(8-g) + [5, 9, 7]
    require([e[0] for e in events] == tags, 'expected one search')
    start, emit = events[33], events[-3]
    width = 1 + int(previous) + (8-g)
    ops = calls[start[4]:emit[4]]
    require(len(ops) == N*width and start[2] < ops[0][0] and ops[-1][1] < emit[2],
            'wrong number or placement of search operations')
    blocks = []
    for pos in range(0, len(ops), width):
        block = ops[pos:pos+width]
        for i, (_, _, _, insn, a, b, z, stall) in enumerate(block):
            require(insn & 0x707f == 43 and insn >> 25 == (2 if i else 0)
                    and not stall and (not i or (b == 0 and z == a.bit_count())),
                    'expected a parent score followed by individual counts')
        blocks.append(block)
    return start[2], emit[2]-start[2], blocks, [e[:2] for e in events]


def align(previous, newest, g):
    """Check each issue-to-issue gap, including the final issue-to-emission gap."""
    s, before, old, payloads = window(previous, g, True)
    t, after, new, other = window(newest, g, False)
    require(payloads == other, 'different outputs')
    gaps = []
    candidate_offsets = set()
    for a, b in zip(old, new, strict=True):
        # PC, instruction word and both halves of the difference image agree.
        # The previous arm needs its first additional count to reach the score
        # already returned by the newest parent instruction.
        require(a[0][2:6] == b[0][2:6] and a[0][6] + a[1][6] == b[0][6],
                'different input or reconstructed parent score')
        gaps.append((a[0][0]-s) - (b[0][0]-t))
        for x, y in zip(a[2:], b[1:], strict=True):
            require(x[2:] == y[2:], 'candidate count drift')
            candidate_offsets.add((x[0]-a[0][0]) - (y[0]-b[0][0]))
    require(gaps[0] == 0, 'gap already present at first issue')
    steps = {y-x for x, y in zip(gaps, gaps[1:])}
    require(len(steps) == 1, 'nonuniform interval between parent issues')
    step = steps.pop()
    require(step > 0 and candidate_offsets == {step}, 'candidate issue offset')
    tail = before - after - gaps[-1]
    require(tail == step, 'gap from last parent issue to emission')
    return dict(previous=before, newest=after, first_gap=gaps[0], last_gap=gaps[-1],
                step=step, tail=tail, candidate_shift=step, saving=before-after)


def read(z, verify, case, g, history, inputs):
    centers, windows, services = inputs
    code = z.read('fw-wired/guest.bin')
    start = history[g]
    traces = []
    for physical in (history[g-1], start):
        key = key_for(case, g, 1, 'wired', physical, start)
        m = json.loads(z.read(key+'/complete.json'))
        raw = z.read(key+'/sim.out')
        require(m['included']['sim.out'] == digest(raw) == m['files'][m['attempt']+'/sim.out']
                and m['sources']['binary'] == digest(code), 'trace or firmware changed')
        text = raw.decode()
        # Recheck all four arms, including the omitted operation, independently
        # of the relative timing test. In particular verify each input operand.
        result = verify(text, code, 'wired', physical, start, windows, services, centers, '0124')
        require(result['choice'] == history[g+1] and all(m[k] == v for k,v in result.items()),
                'trace disagrees with recorded decision or counters')
        traces.append(text)
    return align(*traces, g)


def compute():
    original = json.loads(COMPARISON.read_bytes())
    files = {COMPARISON.name: sha(COMPARISON)}
    reports = {}
    for program, (filename, verify) in PROGRAMS.items():
        path = ROOT/filename
        files[filename] = sha(path)
        require(files[filename] == original['digests'][filename], 'unexpected trace archive')
        rows = {}
        with ZipFile(path) as z:
            require(len(z.namelist()) == len(set(z.namelist())), 'duplicate archive entry')
            for case in paired.DATA:
                source = original['data'][case]
                history = source['history']
                require(len(history) == 5 and history[0] == 0 and all(
                    0 <= b < 256 and a | b == b and (a^b).bit_count() == 1
                    for a,b in zip(history,history[1:])), 'invalid decision sequence')
                rows[case] = [read(z, verify, case, g, history, scenario(case,g,1)) for g in (1,2,3)]
                require([r['saving'] for r in rows[case]] ==
                        source['scalar'][program+'_previous_minus_fresh_search'], 'summary disagrees')
        common = rows['optical'][0]
        fields = ('first_gap', 'last_gap', 'step', 'tail', 'candidate_shift', 'saving')
        require(all(all(r[k] == common[k] for k in fields) for group in rows.values() for r in group),
                'mechanism varies between searches')
        reports[program] = dict(
            **{k:common[k] for k in fields},
            previous_newest_cycles={c:[[r['previous'],r['newest']] for r in group]
                                    for c,group in rows.items()})
    return dict(inputs=files, units='cycles, previous minus newest',
                generations=[1,2,3], pairs_per_program=len(paired.DATA)*3,
                issues_per_search=N, aligned_candidate_calls_per_program=len(paired.DATA)*N*(7+6+5),
                programs=reports)


if __name__ == '__main__':
    require(sys.argv[1:] in ([], ['--write']), 'usage: python3 -B -m edgepulse.ticks [--write]')
    result = compute()
    if sys.argv[1:]:
        save(SUMMARY, result)
    else:
        require(result == json.loads(SUMMARY.read_bytes()), 'tick report drift')
    for version, row in result['programs'].items():
        print(version, result['pairs_per_program'], 'pairs,', result['issues_per_search'],
              'parent issues each,', row['step'], 'cycles per comparison including the tail,',
              row['saving'], 'cycles per search')
