"""Run each report's checks in an isolated, disposable export of a commit.

Inputs come from tracked files. Local results, checkout metadata and tools
are never copied. Keep one small log per target and return failure if any
command fails. Use a fresh destination directory for each attempt.
"""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import resource
import shutil
import signal
import subprocess
import tempfile
import time

TARGETS = {
    'main': ['audit', 'demo'], 'ring': ['ring-audit', 'ring-replay'],
    'drift': ['drift-audit'], 'self': ['self-audit'], 'frontier': ['frontier-audit'],
    'shared': ['shared-audit', 'turning-audit'], 'clocks': ['unseen-audit', 'unseen-twins'],
    'six': ['rewire-all'], 'pulse': ['pulse'], 'pulse-ii': ['edgepulse'],
    'one-slot': ['bridge-audit'], 'seven': ['seven-audit'],
    'eighth': ['eighth-audit'], 'sixteen': ['crossing-audit'],
    'when': ['journal-audit'], 'successor-full': ['successor', 'windows-traces'],
}


def digest(path):
    with path.open('rb') as stream:
        h = sha256()
        for block in iter(lambda: stream.read(1 << 20), b''):
            h.update(block)
        return h.hexdigest()


def snapshot(dest, head):
    with subprocess.Popen(['git', 'archive', head], stdout=subprocess.PIPE) as p:
        subprocess.run(['tar', '-xf', '-', '-C', dest], stdin=p.stdout, check=True)
        if p.wait():
            raise RuntimeError('Git export failed')
    if any((dest/k).exists() for k in ['runs', '.local', '.git']):
        raise RuntimeError('unexpected local directories in export')


def check(dest, log, targets, timeout):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', XDG_CACHE_HOME=str(dest/'tmp/cache'))
    env.pop('PYTHONPATH', None)
    env.pop('MAKEFLAGS', None)
    with log.open('xb') as f:
        p = subprocess.Popen(['make', '-j1', *targets], cwd=dest, env=env,
                             start_new_session=True, stdout=f, stderr=subprocess.STDOUT)
        try:
            return p.wait(timeout)
        except (subprocess.TimeoutExpired, KeyboardInterrupt) as e:
            os.killpg(p.pid, signal.SIGKILL)
            p.wait()
            if isinstance(e, KeyboardInterrupt):
                raise
            return 124


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--only', nargs='+', choices=TARGETS)
    parser.add_argument('--timeout', type=int, default=420)
    parser.add_argument('--rebuild-full', action='store_true',
                        help='also rebuild the full paper and require byte equality (set REPORT_PY)')
    args = parser.parse_args()
    names = args.only or list(TARGETS)
    if len(set(names)) != len(names) or args.timeout <= 0:
        parser.error('use unique reports and a positive per-report timeout')
    if args.rebuild_full and 'successor-full' not in names:
        parser.error('--rebuild-full needs successor-full')
    out = args.directory.resolve()
    out.mkdir(parents=True, exist_ok=False)
    head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
    rows = {}
    if shutil.disk_usage(out).free < 2_000_000_000:
        raise RuntimeError('less than 2 GB free')
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        work = Path(tmp)
        snapshot(work, head)
        for name in names:
            log = out/(name+'.log')
            paper = work/'output/pdf'/(name+'.pdf')
            initial = digest(paper)
            start = time.monotonic()
            targets = list(TARGETS[name])
            if args.rebuild_full and name=='successor-full':
                targets.append('successor-paper')
            status = check(work, log, targets, args.timeout)
            elapsed = round(time.monotonic()-start, 3)
            rows[name] = dict(targets=targets, exit=status, seconds=elapsed,
                              pdf_sha256=initial, unchanged=digest(paper)==initial,
                              log_sha256=digest(log))
            receipt = dict(commit=head, records=rows,
                           max_child_rss=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
            temp = out/'receipt.tmp'
            temp.write_text(json.dumps(receipt, indent=2)+'\n')
            temp.replace(out/'receipt.json')
            print(name, status, elapsed, flush=True)
    if any(r['exit'] or not r['unchanged'] for r in rows.values()):
        raise SystemExit(1)


if __name__ == '__main__':
    main()
