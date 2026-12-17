"""Independent witness checks. Standard library, Python 3.10+. Run with assertions enabled."""

import json
import sys
from fractions import Fraction as Q
from functools import lru_cache
from itertools import combinations
from math import prod
from pathlib import Path

from strips import BETAS, DATA, strips

if not __debug__:
    raise RuntimeError("Enable assertions.")
U = 10**11  # 10^7 units per multiplicative basis point
BASE = 10**7


def shocks(rows):
    r = [(Q(x), k) for x, k in rows]
    assert all(isinstance(k, int) and k > 0 and abs(t) < Q(1, 3) for t, k in r)
    assert all(u < v for (u, _), (v, _) in zip(r, r[1:]))
    return r


def word(counts, s):
    # Dynamic program: at an interior distinct shock choose nothing, either
    # single sign, or an ordered (-,+) pair if its multiplicity is at least two.
    lengths = {0}
    for w in counts:
        old = sorted(lengths)
        for k in old:
            lengths.add(k + 1)
            if w >= 2 and s * (-1) ** k == -1:
                lengths.add(k + 2)
    return max(lengths)


def obstruction(counts, direct):
    # Lower bounds do not assume the residual peak was found numerically.
    # For each subset test the minimum number of necessary sign changes.
    a, b = word(counts, 1), word(counts, -1)
    for p in range(2, 6):
        for seq in combinations(sorted(direct), p):
            signs = [direct[j] for j in seq]
            k = sum(y != z for y, z in zip(signs, signs[1:]))
            if k + (signs[-1] != 1) > a and k + (signs[-1] != -1) > b:
                return seq
    return None


def exact_path(v, n, r, nodes=BETAS):
    degree = len(nodes) - 1
    assert len(r) == len(nodes)
    fixed = shocks(v["fixed"])
    assert n == sum(k for t, k in fixed) + degree
    cuts = list(map(Q, v["cuts"]))
    assert (
        len(cuts) == len(nodes)
        and -Q(1, 3) < cuts[0]
        and cuts[-1] < Q(1, 3)
        and cuts == sorted(cuts)
    )
    # Q(z) is the unique degree at most len(nodes)-1 polynomial left after dividing
    # the reported gross factors by all fixed daily factors.
    quot = [p / prod((1 + l * t) ** m for t, m in fixed) for p, l in zip(r, nodes)]
    coeff = [p / prod(l - y for y in nodes if y != l) for p, l in zip(quot, nodes)]

    def poly(a, b):
        return sum(w * prod(a - b * y for y in nodes if y != l) for w, l in zip(coeff, nodes))

    assert all(poly(l, 1) == p for l, p in zip(nodes, quot))
    assert poly(0, 1) > 0
    # t^degree Q(-1/t) has a root strictly inside each successive interval.
    assert all((-1) ** (degree - i) * poly(-1, t) > 0 for i, t in enumerate(cuts))


def ceil(x):
    return -(-x.numerator // x.denominator)


def finite(v, n, r, nodes=BETAS):
    assert len(r) == len(nodes)
    A = shocks(v["shocks"])
    c = Q(v["cash"])
    assert c > 0 and n == sum(m for x, m in A)
    q = [c * prod((1 + l * x) ** m for x, m in A) / z for l, z in zip(nodes, r)]
    factors = [max(z, 1 / z) for z in q]
    upper = ceil((max(factors) - 1) * U)
    lower = upper - 2
    assert lower > 0
    need = {
        j: 1 if q[j] < 1 else -1 for j in range(len(nodes)) if (factors[j] - 1) * U >= lower
    }
    seq = obstruction([m for x, m in A], need)
    assert seq is not None, (lower, v)
    return lower, upper, seq


@lru_cache(8192)
def log_bounds(a):
    # Enclose log(a) with integers in units of 10^-30 by
    # the atanh series and a geometric remainder bound.
    a = Q(a)
    if a < 1:
        assert a > 0
        x, y = log_bounds(1 / a)
        return -y, -x
    if a == 1:
        return 0, 0
    t = (a - 1) / (a + 1)
    w, z = t.numerator, t.denominator
    w2, z2 = w * w, z * z
    h = 2 * P * w
    d = z
    j = 1
    lower = 0
    while True:
        lower += h // (j * d)
        h *= w2
        d *= z2
        j += 2
        if h * z2 <= (z2 - w2) * j * d:
            break
        assert j < 4000
    return lower, lower + j // 2 + 1


P = 10**30


def limiting(v, r):
    A = shocks(v["shocks"])
    assert not any(t == 0 for t, m in A)
    mult = [m for t, m in sorted(A + [(Q(0), 2)])]
    c = Q(v["cash"])
    b = Q(v["drift"])
    assert c > 0 and P % b.denominator == 0
    errors = []
    for l, p in zip(BETAS, r):
        lo, hi = log_bounds(p / c)
        lo -= int(b * P) * l
        hi -= int(b * P) * l
        for x, m in A:
            u, vv = log_bounds(1 + l * x)
            lo -= vv * m
            hi -= u * m
        errors.append((lo, hi))
    # Least k such that 1+k/U covers the upper end of every ratio.
    peak = max(max(-lo, hi) for lo, hi in errors)
    left, right = 0, U
    assert log_bounds(2)[0] > peak
    while right > left + 1:
        k = (left + right) // 2
        if log_bounds(1 + Q(k, U))[0] >= peak:
            right = k
        else:
            left = k
    upper = right
    lower = upper - 2
    assert lower > 0
    tol = log_bounds(1 + Q(lower, U))[1]
    need = {
        i: 1 if lo > 0 else -1 for i, (lo, hi) in enumerate(errors) if lo >= tol or hi <= -tol
    }
    seq = obstruction(mult, need)
    assert seq is not None, (lower, errors, A)
    return lower, upper, seq


def attest(file):
    inp = strips()
    cert = json.loads(Path(file).read_bytes())
    assert set(cert) == set(inp)
    out = {}
    for k, (n, r) in inp.items():
        a = cert[k]
        row = {}
        try:
            if "first" in a:
                f = a["first"]
                m = f["n"]
                exact_path(f["at"], m, r)
                row["first"] = m
                row["before"] = finite(f["before"], m - 1, r)
                assert ("month" in a) == (m > n) and "all" not in a
                row["all"] = (0, 0, ())
            else:
                assert "month" in a and "all" in a
                row["all"] = limiting(a["all"], r)
            row["month"] = finite(a["month"], n, r) if "month" in a else (0, 0, ())
            assert row["month"][1] >= row["all"][0]
            out[k] = row
        except Exception:
            print("Witness error", k)
            raise
    return out


if __name__ == "__main__":
    file = Path(sys.argv[1]) if len(sys.argv) > 1 else DATA / "witness.json"
    v = attest(file)
    print(len(v), "complete strips verified.")
    for z in ["month", "all"]:
        print(
            z,
            "positive:",
            sum(r[z][0] > 0 for r in v.values()),
            "above 1 bp:",
            sum(r[z][0] > BASE for r in v.values()),
        )
    print("First exact fits:", sum("first" in r for r in v.values()))
    print("All certificates passed.")
