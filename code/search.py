"""Compute paths by alternating fits. An independent file certifies the rational outputs."""

import itertools
import math
from math import expm1, fsum, log1p

from strips import BETAS


def Ls(weights):
    ans = []
    for sig in (1, -1):
        l = 0
        for w in weights:
            l += 2 if w >= 2 and sig * (-1) ** l < 0 else 1
        ans.append(l)
    return tuple(ans)


SUBS = {p: tuple(itertools.combinations(range(5), p)) for p in range(3, 6)}


def certified(r, w):
    L = Ls(w)
    best = 0
    err = max(map(abs, r))
    for p in range(3, 6):
        for J in SUBS[p]:
            if any(r[i] * r[j] >= 0 for i, j in zip(J, J[1:])):
                continue
            if all(p - 1 + int(r[J[-1]] * sig < 0) > k for k, sig in zip(L, (1, -1))):
                best = max(best, min(abs(r[i]) for i in J))
    return best, err


def measure(X, w, r):
    if (
        not X
        or any(x <= -1 / 3 or x >= 1 / 3 for x in X)
        or any(a >= b for a, b in zip(X, X[1:]))
    ):
        return
    e = [y - fsum(c * log1p(l * x) for c, x in zip(w, X)) for l, y in zip(BETAS, r)]
    cash = (min(e) + max(e)) / 2
    rr = [a - cash for a in e]
    lo, hi = certified(rr, w)
    return (hi - lo, hi, lo, X, w, cash, rr)


def span(D, x):
    return log1p(D[1] * x) - log1p(D[0] * x)


def inv(D, v):
    b, a = D
    z = expm1(v)
    if (a - b) - z * b <= 0:
        return math.inf if v >= 0 else -math.inf
    return z / ((a - b) - z * b)


def single(n, r):
    for i, j, k in SUBS[3]:
        x = inv((BETAS[i], BETAS[k]), (r[k] - r[i]) / n)
        if abs(x) < 1 / 3:
            yield measure((x,), (n,), r)


def bisect(f, a, b, k=53):
    for i in range(k):
        x = (a + b) / 2
        if x == a or x == b:
            break
        if f(x) < 0:
            a = x
        else:
            b = x
    return (a + b) / 2


A = -1 / 3 + 1e-12
B = 1 / 3 - 1e-12


def pair(D, H, u, v, k1=51):
    # D[1] through D[0] is strictly concave.
    t = inv(D[0], H[0] / (u + v))
    if not A < t < B or (u + v) * span(D[1], t) < H[1] - 1e-14:
        return
    E = span(D[0], B)
    low = max(A, inv(D[0], (H[0] - v * E) / u))
    if low >= t:
        return

    def y(x):
        return min(B, max(A, inv(D[0], (H[0] - u * span(D[0], x)) / v)))

    def gap(x):
        return u * span(D[1], x) + v * span(D[1], y(x)) - H[1]

    if gap(low) > 1e-13:
        return
    x = bisect(gap, low, t, k1)
    return x, y(x)


def doubles(n, r, full=False):
    for J in SUBS[4]:
        D = [(BETAS[i], BETAS[k]) for i, k in zip(J, J[2:])]
        H = [r[k] - r[i] for i, k in zip(J, J[2:])]
        for u in range(1, n) if full else [1, n - 1]:
            ans = pair(D, H, u, n - u)
            if ans:
                yield measure(ans, (u, n - u), r)


def best_two(n, r):
    vals = [z for z in itertools.chain(single(n, r), doubles(n, r)) if z]
    return min(vals, key=lambda v: v[:2]) if vals else None


ALL_D = tuple(zip(BETAS, BETAS[2:]))


def triple(H, a, b, c, iterations=40, D=ALL_D):
    p = pair(D, H, a, b + c)
    q = pair(D, H, a + b, c)
    if not p or not q:
        return

    def residual(x, y, z):
        return fsum((a * span(D[2], x), b * span(D[2], y), c * span(D[2], z), -H[2]))

    if residual(p[0], p[1], p[1]) > 3e-13 or residual(q[0], q[0], q[1]) < -3e-13:
        return
    lo, hi = p[0], q[0]
    out = None
    for t in range(iterations):
        x = (lo + hi) * 0.5
        r = pair(D, (H[0] - a * span(D[0], x), H[1] - a * span(D[1], x)), b, c, 45)
        if not r:
            break
        y, z = r
        out = x, y, z
        if residual(x, y, z) < 0:
            lo = x
        else:
            hi = x
    return out


def tris(n, r):
    H = [b - a for a, b in zip(r, r[2:])]
    # A change of sign in the two-group residual locates a possible middle singleton.
    # This is a search shortcut only. Every accepted result is checked independently.
    blocks = [(1, n - 2, 1)] if n > 2 else []
    i, j = 1, n - 1
    while i + 1 < j:
        k = (i + j) // 2
        p = pair(ALL_D, H, k, n - k)
        if p is None:
            break
        a, b = p
        diff = k * span(ALL_D[2], a) + (n - k) * span(ALL_D[2], b) - H[2]
        if diff < 0:
            i = k
        else:
            j = k
    if j == i + 1:
        blocks.append((i, 1, n - i - 1))
    elif n < 80:
        blocks.extend((u, 1, n - u - 1) for u in range(1, n - 1))
    for w in blocks:
        ans = triple(H, *w)
        if ans:
            yield measure(ans, w, r)


def fit3(n, r):
    x = best_two(n, r)
    if x and x[0] < 2e-11:
        return x, None, None
    a = [z for z in tris(n, r) if z]
    return min(a + ([x] if x else []), key=lambda z: z[:2], default=None), a, r


def bridge(pair_curves, r):
    # Damped, minimum-norm Newton steps are used only to find a witness.
    import numpy as np

    assert len(pair_curves) >= 2

    def expand(s):
        _, _, _, X, w, _, _ = s
        return np.repeat(X, w)

    q0, q1 = sorted(pair_curves, key=lambda s: s[6][0])[:: len(pair_curves) - 1]
    if q0[-1][0] * q1[-1][0] >= 0:
        raise ValueError("expected opposed directions")
    l = np.array(BETAS, dtype=float)[:, None]

    def errors(X):
        v = np.asarray(r) - np.log1p(l * X).sum(axis=1)
        return v - v.mean()

    for tau in [0.5, 0.25, 0.8, 0.125, 0.94, 0.04]:
        y = expand(q0) * (1 - tau) + expand(q1) * tau
        for _ in range(48):
            e = errors(y)
            if np.max(abs(e)) < 2e-14:
                return tuple(sorted(map(float, y)))
            j = l / (1 + l * y)
            d = np.linalg.lstsq(j - j.mean(axis=0), e, rcond=1e-14)[0]
            for i in range(27):
                z = y + 2.0**-i * d
                if np.max(abs(z)) < 1 / 3 and np.linalg.norm(errors(z)) < np.linalg.norm(e):
                    y = z
                    break
            else:
                break
    raise ArithmeticError("no bridge")
