"""Sharp comparisons with log concavity and a concave log quadratic."""

from fractions import Fraction as Q
from itertools import combinations
from math import lcm, prod

from strips import BETAS
from verify import U


def directions(nodes):
    for i, j, k in combinations(range(len(nodes)), 3):
        a, b, c = nodes[i], nodes[j], nodes[k]
        yield ((i, j, k), (c - b, a - c, b - a))
    for ids in combinations(range(len(nodes)), 4):
        den = [prod(nodes[i] - nodes[j] for j in ids if i != j) for i in ids]
        D = lcm(*den)
        z = [D // d for d in den]
        for s in (1, -1):
            yield ids, tuple(s * t for t in z)


def gap(y):
    hull, quad = (Q(1), 1), (Q(1), 1)
    for ids, w in directions(BETAS):
        assert sum(w) == sum(BETAS[i] * t for i, t in zip(ids, w)) == 0
        q = sum(BETAS[i] ** 2 * t for i, t in zip(ids, w))
        assert q >= 0 and ((q > 0) == (len(ids) == 3))
        a = prod(y[i] ** t for i, t in zip(ids, w))
        b = sum(map(abs, w))
        if a <= 1:
            continue
        if q > 0 and a ** hull[1] > hull[0] ** b:
            hull = a, b
        if a ** quad[1] > quad[0] ** b:
            quad = a, b
    return enclose(*hull), enclose(*quad)


def enclose(a, b):
    if a == 1:
        return (0, 0)
    l, h = 0, U
    assert a < 2**b
    while h > l + 1:
        k = (l + h) // 2
        if (U + k) ** b * a.denominator <= a.numerator * U**b:
            l = k
        else:
            h = k
    return (l, h)
