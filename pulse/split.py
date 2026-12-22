"""Public development partition. Never loads the evaluation archive."""
from hashlib import sha256
from struct import pack

from .data_model import train, FIT_ROWS
from tools.record import require

FULL = (1 << 64) - 1
SEED = b'pulse v1 2026-12-22'


def partition(pilot=False):
    rows = train()
    if pilot:
        # No pilot example is scored as a development or validation example.
        pool = rows[:800]
    else:
        seen = {x for x, y in rows[:FIT_ROWS]}
        pool = []
        for x, y in rows[FIT_ROWS:]:
            if x not in seen:
                pool.append((x, y))
                seen.add(x)
        require(len(pool) == 792, 'development cardinality')
    pool.sort(key=lambda p: sha256(SEED + pack('<Q', p[0])).digest())
    return ([pool[i:i+128] for i in range(0,512,128)],
            [pool[i:i+32] for i in range(512,640,32)], pool[640:])


def fingerprint():
    w, s, v = partition()
    return [sha256(b''.join(pack('<QB', x, y) for x, y in g)).hexdigest() for g in w+s+[v]]
