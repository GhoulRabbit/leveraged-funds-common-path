"""Find limiting candidates. The separate verifier supplies rigorous upper and lower bounds."""

import math
from math import fsum, log1p

from search import ALL_D, SUBS, A, B, bisect, certified, span
from strips import BETAS


def chord(D, x):
    return span(D, x) / (D[1] - D[0])


def measured(X, w, r, drift):
    # Insert a block of arbitrarily many vanishing increments in its asymptotic position.
    rows = sorted(list(zip(X, w)) + [(0, 2)])
    if any(not A < x < B for x in X):
        return
    e = [
        y - fsum([l * drift] + [c * log1p(l * x) for c, x in zip(w, X)])
        for l, y in zip(BETAS, r)
    ]
    a = (min(e) + max(e)) / 2
    rr = [x - a for x in e]
    lo, hi = certified(rr, [c for x, c in rows])
    return hi - lo, hi, lo, tuple(X), tuple(w), a, rr, drift


def lowdim(r):
    for i, j, k in SUBS[3]:
        yield measured((), (), r, (r[k] - r[i]) / (BETAS[k] - BETAS[i]))
    for i, j, k, l in SUBS[4]:
        a = (BETAS[i], BETAS[k])
        b = (BETAS[j], BETAS[l])
        s = (r[k] - r[i]) / (a[1] - a[0])
        t = (r[l] - r[j]) / (b[1] - b[0])
        if s <= t:
            continue
        for sign in (-1, 1):
            gap = lambda z: chord(a, z * sign) - chord(b, z * sign) - (s - t)
            if gap(B) <= 0:
                continue
            x = sign * bisect(gap, 0, B, 56)
            yield measured((x,), (1,), r, s - chord(a, x))


def ab(x):
    t = chord(ALL_D[1], x)
    return chord(ALL_D[0], x) - t, t - chord(ALL_D[2], x)


def at(a, sign):
    return sign * bisect(lambda t: ab(sign * t)[0] - a, 0, B, 57)


def candidates(r):
    J = [(r[j + 2] - r[j]) / (b - a) for j, (a, b) in enumerate(ALL_D)]
    am = J[0] - J[1]
    bm = J[1] - J[2]
    if min(am, bm) <= 0:
        return

    def val(X, w):
        drift = fsum([J[1]] + [-c * chord(ALL_D[1], x) for c, x in zip(w, X)])
        return measured(X, w, r, drift)

    # two opposite jumps
    def mix(z):
        return at(z, -1), at(am - z, 1)

    def gap(z):
        return fsum([ab(x)[1] for x in mix(z)] + [-bm])

    cap = min(am, ab(A)[0])
    if gap(0) < 0 < gap(cap):
        z = bisect(gap, 0, cap, 52)
        yield val(mix(z), (1, 1))
    # a block of jumps of one sign plus one smaller jump
    if bm == am * 0.5:
        return
    sig = 1 if bm < am * 0.5 else -1

    def ratio(z):
        a, b = ab(z)
        return bm / am - b / a if a else bm / am - 0.5

    t = bisect(ratio, A, B, 58)
    if not ab(t)[0]:
        return
    k = math.floor(am / ab(t)[0])
    if not k or k > 10**9:
        return

    def block(z):
        return at((am - z) / k, sig), at(z, sig)

    def diff(z):
        x, y = block(z)
        return sig * fsum([k * ab(x)[1], ab(y)[1], -bm])

    lo = max(0.0, am - k * ab(A)[0]) if sig < 0 else 0.0
    hi = am / (k + 1)
    if lo >= hi:
        return
    z = bisect(diff, lo, hi, 54)
    yield val(block(z), (k, 1))


def limiting(r):
    x = min((s for s in lowdim(r) if s), key=lambda v: v[:2])
    if x[0] < 5e-11:
        return x, []
    a = [z for z in candidates(r) if z]
    return min([x] + a, key=lambda v: v[:2]), a
