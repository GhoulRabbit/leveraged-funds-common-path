"""Build the three tables of witnesses. The verifier does not import this search code."""

import itertools
import json
import math
import sys
from collections import Counter
from math import exp, log
from pathlib import Path

from limit import limiting
from search import bridge, fit3
from strips import strips


def decimal(x):
    return format(x, ".19f")


def encode(s):
    X, w = s[3:5]
    obj = {
        "cash": decimal(exp(s[5])),
        "shocks": [[decimal(x), v] for x, v in sorted(zip(X, w))],
    }
    if len(s) == 8:
        obj["drift"] = decimal(s[7])
    return obj


def exact(x):
    # Drop four shocks. The verifier interpolates the residual quartic over Q
    # and reconstructs real shocks by separation.
    z = sorted(set(x))
    assert len(z) >= 4
    a = max(
        itertools.combinations(z, 4),
        key=lambda t: math.prod([b - a for a, b in itertools.combinations(t, 2)]),
    )
    w = Counter(x)
    for y in a:
        w[y] -= 1
    cuts = [-0.333332] + [(a[i] + a[i + 1]) / 2 for i in range(3)] + [0.333332]
    return {
        "fixed": [[decimal(y), v] for y, v in sorted(w.items()) if v],
        "cuts": list(map(decimal, cuts)),
    }


def minimum(n, r):
    cache = {}

    def trial(m):
        if m not in cache:
            s, t, _ = fit3(m, r)
            if s is None:
                raise ValueError(m)
            if s[0] < 1e-10:
                cache[m] = False, s
            else:
                cache[m] = True, bridge(t, r)
        return cache[m]

    if trial(n)[0]:
        lo, hi = 3, n
    else:
        lo, hi = n, n * 2
        while not trial(hi)[0]:
            lo, hi = hi, hi * 2
            if hi > 1000:
                raise ValueError("no upper witness")
    while hi > lo + 1:
        mid = (lo + hi) // 2
        if trial(mid)[0]:
            hi = mid
        else:
            lo = mid
    assert not trial(lo)[0] and trial(hi)[0]
    return [hi, trial(lo)[1], trial(hi)[1]]


def produce(k, n, data):
    r = [log(float(y)) for y in data]
    s, t, _ = fit3(n, r)
    out = {}
    if s[0] < 1e-10:
        out["month"] = encode(s)
        u, other = limiting(r)
        if u[0] < 1e-10:
            out["all"] = encode(u)
    if "all" not in out:
        m, c, x = minimum(n, r)
        out["first"] = {"n": m, "before": encode(c), "at": exact(x)}
        assert ("month" in out) == (n < m)
    assert "month" in out or "first" in out
    return out


def freeze(out, file):
    file.write_text(
        json.dumps(out, ensure_ascii=True, sort_keys=True, separators=(",", ":")) + "\n",
        encoding="utf8",
        newline="\n",
    )


if __name__ == "__main__":
    output = Path(sys.argv[1])
    paths = {k: produce(k, n, v) for k, (n, v) in strips().items()}
    freeze(paths, output)
    if len(sys.argv) > 2:
        n, data = strips()["SP_2020-03"]
        profile = {j: encode(fit3(j, [log(float(y)) for y in data])[0]) for j in range(3, 34)}
        freeze(profile, Path(sys.argv[2]))
    print(Counter(tuple(sorted(s)) for s in paths.values()))
