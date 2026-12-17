"""Refit the observed number of sessions after omitting one fund at a time."""

import itertools
import json
import sys
from collections import Counter
from math import fsum, log, log1p
from pathlib import Path

from construct import decimal, encode, freeze
from search import A, B, Ls, inv, pair, triple
from strips import BETAS, strips


def candidates4(n, r, J):
    for p in [3, 4]:
        for T in itertools.combinations(J, p):
            i, j, k = T[:3]
            if p == 3:
                x = inv((BETAS[i], BETAS[k]), (r[k] - r[i]) / n)
                a = [((x,), [n])]
            else:
                d = [(BETAS[ii], BETAS[kk]) for ii, kk in zip(T, T[2:])]
                h = [r[kk] - r[ii] for ii, kk in zip(T, T[2:])]
                a = [(pair(d, h, u, n - u), [u, n - u]) for u in (1, n - 1)]
            for xx, w in a:
                if not xx or max(map(abs, xx)) >= 1 / 3:
                    continue
                ee = {j: r[j] - fsum(c * log1p(BETAS[j] * z) for z, c in zip(xx, w)) for j in J}
                c = 0.5 * (max(ee.values()) + min(ee.values()))
                rr = [ee[j] - c for j in T]
                e = max(ee.values()) - c
                if min(abs(z) for z in rr) < e - 5e-12 or e < 1e-12:
                    continue
                if any(u * v >= 0 for u, v in zip(rr, rr[1:])):
                    continue
                if all(p - 1 + int(rr[-1] * sgn < 0) > k for k, sgn in zip(Ls(w), (1, -1))):
                    return encode((0, 0, 0, xx, w, c, rr))
    d = [(BETAS[i], BETAS[j]) for i, j in zip(J, J[1:])]
    h = [r[j] - r[i] for i, j in zip(J, J[1:])]
    for b in range(n - 2, 0, -1):
        for a in range(1, n - b):
            w = (a, b, n - b - a)
            ans = triple(h, *w, D=d, iterations=49)
            if ans and A < ans[0] < ans[1] < ans[2] < B:
                cuts = [-0.333332, (ans[0] + ans[1]) / 2, (ans[1] + ans[2]) / 2, 0.333332]
                return {
                    "fixed": [[decimal(t), j - 1] for t, j in zip(ans, w) if j >= 2],
                    "cuts": list(map(decimal, cuts)),
                }
    raise ValueError(("no fit", n, r, J))


def all4(source):
    w = json.loads(Path(source).read_bytes())
    res = {}
    for k, (n, r) in strips().items():
        if "month" not in w[k]:
            continue
        out = []
        for j in range(5):
            J = tuple(i for i in range(5) if i != j)
            out.append(candidates4(n, [log(float(z)) for z in r], J))
        res[k] = out
    return res


if __name__ == "__main__":
    result = all4(sys.argv[1])
    print(Counter(sum("cash" in a for a in v) for v in result.values()))
    freeze(result, Path(sys.argv[2]))
