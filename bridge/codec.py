"""Round-trip the bit-level payload model. Count all per-block tags and tables."""
from .maps import CONF

N, K = CONF["block"], CONF["slots"]


def tokens(word, ds):
    best = [()]  # byte prefix -> shortest printing, tie break by code sequence
    for j in range(1, 5):
        ways = [best[-1] + (word[j-1],)]
        for i, s in enumerate(ds):
            if j >= len(s) and word[j-len(s):j] == s:
                ways.append(best[j-len(s)] + (256+i,))
        best.append(min(ways, key=lambda x: (len(x), x)))
    return best[-1]


def encode(words, ds, expected, nwords=N):
    if len(words) != nwords or len(ds) > K:
        raise ValueError("block")
    stream = [i for w in words for i in tokens(w, ds)]
    if len(stream) != expected:
        raise ValueError("wrong press count")
    if CONF["table_bits"] + CONF["token_bits"]*len(stream) >= 32*nwords:
        return "0" + "".join(f"{v:08b}" for w in words for v in w)
    out = ["1"]
    for stamp in list(ds) + [b"\0\0"]*(K-len(ds)):
        out.append(f"{len(stamp)-2:02b}")
        out.extend(f"{v:08b}" for v in stamp.ljust(4, b"\0"))
    out.extend(f"{i:09b}" for i in stream)
    return "".join(out)


def decode(bits, nwords=N):
    pos = 0
    def read(n):
        nonlocal pos
        if pos+n > len(bits):
            raise ValueError("truncated")
        pos += n
        return int(bits[pos-n:pos], 2)
    if not read(1):
        out = [bytes(read(8) for _ in range(4)) for _ in range(nwords)]
    else:
        table = []
        for _ in range(K):
            n = 2+read(2)
            s = bytes(read(8) for _ in range(4))
            if n > 4 or any(s[n:]):
                raise ValueError("malformed stamp")
            table.append(s[:n])
        out = []
        for _ in range(nwords):
            word = b""
            while len(word) < 4:
                token = read(9)
                if token >= 256+K:
                    raise ValueError("bad code")
                word += bytes([token]) if token < 256 else table[token-256]
            if len(word) != 4:
                raise ValueError("overflow")
            out.append(word)
    if pos != len(bits):
        raise ValueError("trailing bits")
    return out
