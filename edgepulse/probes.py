"""Exact queries for a stable selector. All codewords use the full-score byte."""
import itertools
from .oracle import layer
from tools.record import require

WORDS = (0x98a865f0fd07a60f,0x9b870fdb894bffe1,0x7ba17a87ae4ea8c8,0x74c34fbb71c35ce2)
SINGLE = 0x5a3724e958a6172d
SPLIT = 0x269e10ea793d8893


def table(word):
    results = [word.bit_count()]
    for j in range(8):
        value = layer(word,j)
        results += [v+value for v in results]
    require(max(results)<256,'overflow on diagnostic')
    return results


def signature(words=WORDS):
    return list(zip(*(table(x) for x in words),strict=True))


def decode(reads):
    """Use agreement with three of four full-score bytes, or reject."""
    require(len(reads)==4 and all(type(v) is int and 0<=v<256 for v in reads),'four bytes')
    candidates = [mask for mask,code in enumerate(signature()) if
                  sum(a==b for a,b in zip(code,reads,strict=True))>=3]
    require(len(candidates)==1,'uncorrectable or ambiguous')
    return candidates[0]


def certify():
    rows = signature()
    for j,k in itertools.combinations(range(4),2):
        require(len({(r[j],r[k]) for r in rows})==256,'collision')
    first = table(SINGLE)
    for weight in (1,7):
        require(len({first[m] for m in range(256) if m.bit_count()==weight})==8,'singleton')
    split = table(SPLIT)
    require(len({(split[m&15],split[m&240]) for m in range(256)})==256,'split signature')
    # Independent finite check of the weakest part of the lower bound.
    cases = 0
    for sequence in itertools.combinations(range(17),8):
        sums = {a+b for a,b in itertools.combinations(sequence,2)}
        require(len(sums)<28,'pair-sum counterexample')
        cases += 1
    return dict(probes=[f'{x:016x}' for x in WORDS],maxima=[max(v) for v in zip(*rows)],
                distinct_pairs=6,settings=len(rows),pair_sum_cases=cases)


def self_check():
    """Compile the four words as an expected-setting test for the guest."""
    lines = ['INLINE U probe_failed(U mask) {','    U wrong=0;']
    for j,x in enumerate(WORDS):
        values = ','.join(str(v) for v in table(x))
        lines += [f'    static const unsigned char q{j}[256]={{{values}}};',
                  f'    wrong+=((op0(0x{x&0xffffffff:08x}u,0x{x>>32:08x}u)>>24)!=q{j}[mask]);']
    return '\n'.join(lines+['    return wrong>1;', '}'])


if __name__=='__main__':
    print(certify())
