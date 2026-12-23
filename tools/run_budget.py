"""Report project space. No writes, network calls or link traversal."""
from pathlib import Path
import os
import shutil


def measure(path):
    count = size = 0
    for folder, dirs, files in os.walk(path):
        dirs[:] = [d for d in dirs if not (Path(folder)/d).is_symlink()]
        for name in files:
            try:
                st = (Path(folder)/name).lstat()
            except FileNotFoundError:
                continue  # A concurrent build can replace temporary files.
            size += st.st_blocks * 512
            count += 1
    return count, size


def main():
    free = shutil.disk_usage('.').free
    targets = [Path(d) for d in ('runs', 'tmp', 'journal/longer/.scratch', '.local', '.git')]
    totals = {}
    print('Allocated bytes by file. APFS sharing can reduce the actual space freed.')
    print(f'{"GB":>8} {"Files":>9}  Directory')
    for path in targets:
        if path.is_symlink() or not path.is_dir():
            continue
        count, size = measure(path)
        totals[path] = size
        print(f'{size/1e9:8.3f} {count:9,d}  {path}')
    print(f'{free/1e9:.2f} GB available on the project volume.')
    if sum(totals.get(p,0) for p in targets[:3]) >= 2_000_000_000 or free < 10_000_000_000:
        print('Review completed runs before the next large job. See STORAGE.md.')
    print('Read only. No automatic uploads or deletions.')


if __name__ == '__main__':
    main()
