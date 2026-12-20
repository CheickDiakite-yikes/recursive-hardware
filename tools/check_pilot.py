#!/usr/bin/env python3
"""Independent two-state ROBDD audit of two fixed QiMeng output-88 fixtures.

Python 3.10+, standard library only. No part of the original parser/evaluator
is imported. Only the small, acyclic, one-bit assignment syntax in this pair
is recognized. This is not a general Verilog front end or a CPU proof.
Method: R. E. Bryant, Graph-Based Algorithms for Boolean Function Manipulation
(1986), https://doi.org/10.1109/TC.1986.1676819
"""
import hashlib
import json
import re
from functools import cache
from pathlib import Path

HERE = Path(__file__).resolve().parents[1] / 'fixtures' / 'qimeng-bit88'
DIGESTS = {
    'published.v': 'c4e9b29d0bc0132e153aff2521519ec7a59a53e48940ecf6cbd81e5734e25e59',
    'regenerated.v': 'ceadf6b2674a3de39174c105ebabc9d51a47efae5cc85528ab0688f37c4a4646',
}


def need(condition, why):
    if not condition:
        raise ValueError(why)


class BDD:
    def __init__(self, reverse=False):
        self.nodes = [None, None]  # False and True
        self.unique = {}
        self.order = max if reverse else min

    def node(self, index, low, high):
        if low == high:
            return low
        triple = (index, low, high)
        if triple not in self.unique:
            self.unique[triple] = len(self.nodes)
            self.nodes.append(triple)
        return self.unique[triple]

    def bit(self, i):
        return self.node(i, 0, 1)

    @cache
    def apply(self, op, a, b):
        if a < 2 and b < 2:
            return {'&': a & b, '|': a | b, '^': a ^ b}[op]
        top = self.order(self.nodes[t][0] for t in (a, b) if t >= 2)

        def split(t):
            if t >= 2 and self.nodes[t][0] == top:
                return self.nodes[t][1:]
            return t, t

        a0, a1 = split(a)
        b0, b1 = split(b)
        return self.node(top, self.apply(op, a0, b0), self.apply(op, a1, b1))

    def reachable(self, root):
        seen, stack = set(), [root]
        while stack:
            n = stack.pop()
            if n >= 2 and n not in seen:
                seen.add(n)
                stack.extend(self.nodes[n][1:])
        return seen

    def witness(self, root):
        need(root != 0, 'No satisfying assignment')
        ones = set()
        while root >= 2:
            bit, lo, hi = self.nodes[root]
            if lo != 0:
                root = lo
            else:
                ones.add(bit)
                root = hi
        return ones  # every other input is zero

    def evaluate(self, root, ones):
        while root >= 2:
            bit, lo, hi = self.nodes[root]
            root = hi if bit in ones else lo
        return root


def parse(source, g):
    """Read bottom-up. Every reference must already have a driver or be an input."""
    lines = [''.join(s.partition('//')[0].split()) for s in source.splitlines()]
    lines = [s for s in lines if s]
    need(lines[:3] == ['modulemodule_output_bit_88(i,o);', 'input[1893:0]i;',
                      'outputo;'] and lines[-1] == 'endmodule', 'Unexpected module')
    equations, widths, values, used = [], {}, {}, set()
    for s in lines[3:-1]:
        wire = re.fullmatch(r'wire\[(-?\d+):0\](l_\d+);', s)
        if wire:
            need(wire[2] not in widths, 'Duplicate declaration')
            widths[wire[2]] = int(wire[1])
        else:
            eq = re.fullmatch(r'assign(o|l_\d+\[\d+\])=(.+);', s)
            need(eq, 'Unhandled line ' + s)
            equations.append(eq.groups())

    def atom(name):
        if name.startswith('i['):
            index = int(name[2:-1])
            need(0 <= index < 1894, 'Bad input bit')
            used.add(index)
            return g.bit(index)
        return values[name]

    for lhs, rhs in reversed(equations):
        need(lhs not in values, 'Duplicate assignment')
        if lhs != 'o':
            bus, idx = lhs[:-1].split('[')
            need(0 <= int(idx) <= widths[bus], 'Undeclared wire bit')
        tokens = re.findall(r'(?:i|l_\d+)\[\d+\]|[()!&|]', rhs)
        need(''.join(tokens) == rhs, 'Unhandled expression ' + rhs)
        tokens.reverse()

        def expression(level=0):
            tok = tokens.pop()
            if tok == '(':
                left = expression()
                need(tokens.pop() == ')', 'Missing closing parenthesis')
            elif tok == '!':
                left = g.apply('^', expression(3), 1)
            else:
                left = atom(tok)
            prec = {'|': 1, '&': 2}
            while tokens and prec.get(tokens[-1], -1) >= level:
                op = tokens.pop()
                left = g.apply(op, left, expression(prec[op] + 1))
            return left

        values[lhs] = expression()
        need(not tokens, 'Trailing tokens')
    return values['o'], used


def load_spec(g):
    # i[1696:1727] in ascending index order represents inst[31:0].
    def field(lsb, width, value):
        yes = 1
        for k in range(width):
            bit = g.bit(1727 - lsb - k)
            if not (value >> k) & 1:
                bit = g.apply('^', bit, 1)
            yes = g.apply('&', yes, bit)
        return yes

    forms = 0
    for f3 in (0, 1, 2, 4, 5):
        forms = g.apply('|', forms, field(12, 3, f3))
    legal = g.apply('&', field(0, 7, 3), forms)
    write = field(7, 5, 2)
    # Bit 7 of every allowed width is unmodified. No fault. Data already present.
    expected = g.apply('|', g.apply('&', write, g.bit(1784)),
                       g.apply('&', g.apply('^', write, 1), g.bit(88)))
    return legal, expected


def audit(sources, reverse):
    g = BDD(reverse)
    ref, a = parse(sources['published.v'], g)
    new, b = parse(sources['regenerated.v'], g)
    need(len(a | b) == 22, 'Unexpected input set')
    need(ref == new, 'Canonical roots disagree')
    legal, expected = load_spec(g)
    need(g.apply('&', legal, g.apply('^', expected, new)) == 0,
         'Mismatch against the independent load specification')
    changed = sources['regenerated.v'].replace('i[1784]', 'i[1785]')
    broken, _ = parse(changed, g)
    witness = g.witness(g.apply('&', legal, g.apply('^', expected, broken)))
    good, bad = (g.evaluate(r, witness) for r in (new, broken))
    instruction = sum(1 << (1727 - i) for i in witness if 1696 <= i <= 1727)
    oracle = int((1784 if (instruction >> 7) & 31 == 2 else 88) in witness)
    need((instruction & 127) == 3 and ((instruction >> 12) & 7) in (0, 1, 2, 4, 5)
         and good == oracle and good != bad, 'Invalid negative control')
    return {
        'variable_order': 'descending' if reverse else 'ascending',
        'referenced_input_bits': len(a | b), 'covered_assignments': 1 << len(a | b),
        'same_root': True, 'nonterminal_nodes_per_reduced_graph': len(g.reachable(new)),
        'load_mismatch_satisfiable': False,
        'fault_witness': {'one_indices_all_others_zero': sorted(witness),
                          'instruction': f'0x{instruction:08x}',
                          'expected': oracle, 'regenerated': good, 'miswired': bad},
    }


def main():
    sources = {}
    for file, digest in DIGESTS.items():
        data = (HERE / file).read_bytes()
        need(hashlib.sha256(data).hexdigest() == digest, 'Unexpected bytes in ' + file)
        sources[file] = data.decode('ascii')
    print(json.dumps([audit(sources, reverse) for reverse in (False, True)], indent=2))


if __name__ == '__main__':
    main()
