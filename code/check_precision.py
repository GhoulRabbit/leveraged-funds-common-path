"""Verify the minimum reset counts throughout the rounding boxes."""

import json
import sys
from fractions import Fraction as Q
from math import prod
from pathlib import Path

from strips import BETAS, DATA, strips
from verify import U, exact_path, finite, limiting, obstruction, shocks

DELTA = Q(1, 200000000)


def corner(r, j):
    assert j in range(32)
    return tuple(p + (DELTA if j & (1 << i) else -DELTA) for i, p in enumerate(r))


def exclusion(v, n, r):
    S = shocks(v["shocks"])
    cash = Q(v["cash"])
    assert cash > 0 and sum(m for t, m in S) == n
    need = {}
    for j, (b, p) in enumerate(zip(BETAS, r)):
        z = cash * prod((1 + b * t) ** m for t, m in S)
        if p - DELTA > z:
            need[j] = 1
        if p + DELTA < z:
            need[j] = -1
    assert obstruction([m for t, m in S], need) is not None


def certify_boxes(witness, extra):
    inp = strips()
    w = json.loads(Path(witness).read_bytes())
    e = json.loads(Path(extra).read_bytes())
    rows = {}
    for k, (n, r) in inp.items():
        a = w[k]
        if "first" not in a:
            # Strict signs at the limiting candidate persist under every change up to DELTA.
            lo, hi, _ = limiting(a["all"], r)
            assert lo * min(r) > DELTA * (U + lo)
            continue
        m = a["first"]["n"]
        f = e.get(k, {"low": m, "high": m})
        l, h = f["low"], f["high"]
        assert l <= m <= h
        if l == h:
            exclusion(a["first"]["before"], m - 1, r)
        else:
            exact_path(f["smallest"], l, corner(r, f["easy"]))
            exclusion(f["before"], l - 1, r)
            finite(f["hard_before"], h - 1, corner(r, f["hard"]))
        if "vertices" in f:
            assert len(f["vertices"]) == 32
        else:
            assert h == m
        for j in range(32):
            exact_path(
                f["vertices"][j] if "vertices" in f else a["first"]["at"], h, corner(r, j)
            )
        assert n < l or n >= h
        rows[k] = (l, h)
    return rows


if __name__ == "__main__":
    files = sys.argv[1:3] or (DATA / "witness.json", DATA / "precision.json")
    result = certify_boxes(*files)
    print("Rounding enclosures:", len(result))
    print("Variable counts:", [(k, l, h) for k, (l, h) in result.items() if l != h])
