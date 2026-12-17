"""Extra witnesses for a half-unit in the sixth decimal of a percentage point."""

import json
import sys
from fractions import Fraction as Q
from math import log
from pathlib import Path

from construct import encode, exact, freeze
from search import bridge, fit3
from strips import strips

DELTA = Q(5, 10**9)


def vertex(r, index):
    return tuple(y + DELTA * (1 if (index >> j) & 1 else -1) for j, y in enumerate(r))


def fit(m, r, need_exact):
    z = [log(float(y)) for y in r]
    v, a, _ = fit3(m, z)
    if need_exact:
        return exact(bridge(a, z))
    return encode(v)


def rounded(w):
    inp = strips()
    out = {}
    for key in ["DJ_2020-06", "DJ_2024-12", "ND_2025-05", "SP_2020-10"]:
        n, r = inp[key]
        lo, hi = {"ND_2025-05": (96, 102), "SP_2020-10": (10, 11)}.get(
            key, (w[key]["first"]["n"],) * 2
        )
        a = {"low": lo, "high": hi}
        if lo != hi:
            a.update(
                easy=10,
                hard=21,
                smallest=fit(lo, vertex(r, 10), True),
                before=fit(lo - 1, vertex(r, 10), False),
                hard_before=fit(hi - 1, vertex(r, 21), False),
            )
        if key != "SP_2020-10":
            a["vertices"] = [fit(hi, vertex(r, j), True) for j in range(32)]
        out[key] = a
    return out


if __name__ == "__main__":
    witnesses = json.loads(Path(sys.argv[1]).read_bytes())
    freeze(rounded(witnesses), Path(sys.argv[2]))
