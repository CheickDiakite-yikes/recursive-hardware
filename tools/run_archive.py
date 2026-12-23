"""Offline pack, check and selective restore for project run files. Python 3.14+."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
from compression import zstd

M = 1 << 20
INDEX = "inventory.jsonl.zst"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def check(cond, error):
    if not cond:
        raise ValueError(error)


def safe(s):
    p = Path(s)
    check(s and not p.is_absolute() and '..' not in p.parts and '.' != s
          and str(p) == s, s)
    return p


def entries(root):
    stack = [str(root)]
    while stack:
        path = stack.pop()
        st = os.lstat(path)
        if stat.S_ISDIR(st.st_mode):
            kind = "dir"
            stack.extend(path + "/" + x for x in sorted(os.listdir(path), reverse=True))
        elif stat.S_ISLNK(st.st_mode):
            kind = "link"
        elif stat.S_ISREG(st.st_mode):
            kind = "file"
        else:
            raise ValueError(path)
        yield path, kind, st


def pack(out, roots):
    out.mkdir(exist_ok=False, parents=True)
    parts = []
    frames = []
    buf = bytearray()
    seen = {}
    stats = {}
    streams = []
    for root in roots:
        p = safe(root)
        check(p.resolve() == Path.cwd()/p and p.is_dir() and
              not out.resolve().is_relative_to(p.resolve()), root)
        check(not any(p.is_relative_to(q) or Path(q).is_relative_to(p) for q in stats), root)
        stats[root] = [0, 0]

    def flush():
        if not buf:
            return
        data = zstd.compress(buf, level=7)
        if not streams or streams[-1].tell() + len(data) > 39*M:
            check(shutil.disk_usage(out).free > 512*M, "Low disk headroom")
            if streams:
                streams[-1].close()
                print("Sealed", parts[-1], flush=True)
            parts.append(f"payload-{len(parts)+1:04d}.zst")
            streams.append((out/parts[-1]).open('xb'))
        f = streams[-1]
        frames.append([parts[-1], f.tell(), len(data), digest(buf)])
        f.write(data)
        buf.clear()

    with zstd.open(out/INDEX, "wt", level=6) as log:
        for root in roots:
            for path, kind, st in entries(root):
                chunks = []
                key = None
                size = 0
                if kind == 'link':
                    key = os.readlink(path)
                if kind == "file":
                    with open(path, 'rb') as f:
                        raw = f.read()
                    size = len(raw)
                    check(size == st.st_size and st.st_mtime_ns == os.lstat(path).st_mtime_ns, path)
                    key = digest(raw)
                    if key not in seen:
                        for i in range(0, size, 8*M):
                            block = raw[i:i+8*M]
                            if len(buf)+len(block) > 8*M:
                                flush()
                            chunks.append((len(frames), len(buf), len(block)))
                            buf.extend(block)
                        seen[key] = chunks
                    else:
                        chunks = seen[key]
                    stats[root][0] += 1
                    stats[root][1] += size
                log.write(json.dumps([path, kind, stat.S_IMODE(st.st_mode), st.st_mtime_ns,
                                      size, key, chunks], separators=(',', ':'))+'\n')
    flush()
    if streams:
        streams[-1].close()
    meta = dict(roots=stats, frames=frames, unique=len(seen),
                files={name: digest((out/name).read_bytes()) for name in parts+[INDEX]})
    (out/'catalog.json').write_text(json.dumps(meta, indent=1)+'\n')
    print(stats, "unique", len(seen), "parts", len(parts))


def inventory(folder):
    with zstd.open(folder/INDEX, 'rt') as f:
        for line in f:
            yield json.loads(line)


def read(folder, prefix=None, dest=None, listing=False, links=False):
    from functools import lru_cache
    meta = json.loads((folder/'catalog.json').read_text())
    hashes = meta["files"]
    checked = set()

    def verify(name):
        if name not in checked:
            check(digest((folder/safe(name)).read_bytes()) == hashes[name], name)
            checked.add(name)

    @lru_cache(maxsize=6)
    def frame(i):
        name, off, size, expected = meta['frames'][i]
        verify(name)
        with (folder/safe(name)).open('rb') as f:
            f.seek(off)
            block = zstd.decompress(f.read(size))
        check(digest(block) == expected, name)
        return block

    verify(INDEX)
    if dest:
        dest.mkdir(exist_ok=False)
    if prefix:
        safe(prefix)
    needed, dirs, syms, tested = set(), [], [], set()
    count = total = 0
    for path, kind, mode, ns, size, key, chunks in inventory(folder):
        if prefix and path != prefix and not path.startswith(prefix+'/'):
            continue
        p = safe(path)
        if kind == 'file':
            count += 1
            total += size
            needed.update(meta['frames'][i][0] for i, _, _ in chunks)
            if not listing and (dest or key not in tested):
                data = b''.join(frame(i)[a:a+b] for i,a,b in chunks)
                check(len(data) == size and digest(data) == key, path)
                tested.add(key)
                if dest:
                    target = dest/p
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with target.open('xb') as f:
                        f.write(data)
                    check(digest(target.read_bytes()) == key, path)
                    target.chmod(mode & 0o777)
                    os.utime(target, ns=(ns,ns))
        elif kind == "dir" and dest:
            (dest/p).mkdir(parents=True, exist_ok=True)
            dirs.append((dest/p,mode,ns))
        elif kind == "link":
            syms.append((p,key))
        else:
            check(kind == "dir", path)
    check(count or dirs or syms, "No matching entries")
    if not prefix and not listing:
        check((count,total)==tuple(map(sum,zip(*meta['roots'].values()))), 'incomplete')
        check(len(tested)==meta['unique'] and checked==set(hashes), 'missing data')
    if dest:
        for p,key in syms:
            print("link" if links else "skipped link", p, key)
            if links:
                (dest/p).parent.mkdir(parents=True, exist_ok=True)
                (dest/p).symlink_to(key)
        for p,mode,ns in reversed(dirs):
            p.chmod(mode & 0o777)
            os.utime(p, ns=(ns,ns))
    if listing:
        print(*sorted(needed),sep='\n')
    print("Listed" if listing else "Verified", count, "files,", total, "bytes,",len(syms),"symlinks")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['pack','list','check','restore'])
    parser.add_argument('archive', type=Path)
    parser.add_argument('paths', nargs='*')
    parser.add_argument('--into', type=Path)
    parser.add_argument('--links', action='store_true', help="Restore trusted symbolic links last")
    a = parser.parse_args()
    if a.action == 'pack':
        check(a.paths and not a.into, "Supply input directories")
        pack(a.archive, a.paths)
    else:
        check(len(a.paths) <= 1 and bool(a.into) == (a.action=='restore'), "Specify --into for restore")
        read(a.archive, a.paths[0] if a.paths else None, a.into, a.action=='list', a.links)
