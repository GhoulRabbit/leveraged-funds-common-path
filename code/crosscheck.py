"""Small second implementation of the descriptive counts and calendar cost restrictions.

This cross-check uses high-precision Decimal logs instead of the certified
rational enclosures in verify.py and fees.py. Run results.py for the proof bounds.
"""

import csv
import sys
from calendar import monthrange
from collections import Counter
from decimal import Decimal as D
from decimal import getcontext
from itertools import combinations
from pathlib import Path

getcontext().prec = 55
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RESULTS = ROOT / "results"
X = (-3, -2, -1, 2, 3)
FIELDS = ("m3", "m2", "m1", "p2", "p3")


def rows(p):
    with open(p, encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


def rebuild():
    # This implementation indexes by class, walking backwards from month 3.
    classes = {r["class_id"]: (r["group"], int(r["lambda"])) for r in rows(DATA / "funds.csv")}
    out = {}
    for f in rows(DATA / "filings.csv"):
        group, lev = classes[f["class_id"]]
        y, m = map(int, f["report_date"].split("-")[:2])
        for j in (3, 2, 1):
            k = (group, f"{y}-{m:02}")
            r = out.setdefault(k, {})
            assert lev not in r
            r[lev] = 1 + D(f[f"month{j}"]) / 100
            m -= 1
            if m == 0:
                m = 12
                y -= 1
    return out


def dd(z, I):
    vals = [z[i] for i in I]
    for k in range(1, len(I)):
        vals = [
            (b - a) / D(X[I[j + k]] - X[I[j]]) for j, (a, b) in enumerate(zip(vals, vals[1:]))
        ]
    return -vals[0]


def moments(wealth):
    top, bottom = D("-Infinity"), D("Infinity")
    H = D("-Infinity")
    logs = [((g - D("5e-9")).ln(), (g + D("5e-9")).ln()) for g in wealth]
    for j in range(32):
        z = [t[int(bool(j & (1 << i)))] for i, t in enumerate(logs)]
        top = max(top, sum(dd(z, I) for I in combinations(range(5), 3)) / 10)
        h = dd(z, tuple(range(5)))
        bottom = min(bottom, h)
        H = max(H, h)
    return (top, bottom, H)


def minimum(items):
    # Try the lower endpoint of each nonempty interval. Empty intervals add a miss.
    return min(
        [len(items)] + [sum(not (a <= x <= b) for a, b in items) for x, y in items if x <= y]
    )


def replay():
    files = rebuild()
    panels = rows(RESULTS / "panels.csv")
    assert len(panels) == len(files) == 405
    stats = Counter()
    curve = {}
    for z in panels:
        key = z["group"], z["month"]
        wealth = [files[key][x] for x in X]
        assert wealth == [D(z["gross_" + s]) for s in FIELDS]
        n = int(z["resets"])
        curve[key] = n, moments(wealth)
        stats["daily"] += D(z["month_lo"]) > 0
        stats["free"] += D(z["all_lo"]) > 0
        for cut in (0, 1):
            if D(z["month_lo"]) > cut:
                stats["joint" + str(cut)] += all(
                    D(z["omit_" + s + "_hi"]) <= cut for s in FIELDS
                )
    assert stats == dict(daily=379, free=373, joint0=146, joint1=44)
    table = rows(RESULTS / "charges.csv")
    assert len(table) == 50
    for entry in table:
        g, clock, v = entry["group"], entry["clock"], D(entry["noise_bp"])
        t = (1 + v / 10000).ln()
        panels1 = {}
        for (a, month), (n, (p, q, r)) in curve.items():
            if g != a:
                continue
            tau = (
                D(monthrange(*map(int, month.split("-")))[1]) / 365
                if clock == "calendar"
                else D(n) / 252
            )
            panels1[month] = (tau, p + t * D(73) / 200, q - 2 * t / 15, r + 2 * t / 15)
        L = max(-r / tau for tau, p, q, r in panels1.values())
        h = max(
            ((max(q + tau * L, 0)) ** D(".5") - p) * 400 * 10000 / 73 / tau
            for tau, p, q, r in panels1.values()
        )
        assert int(max(h, 0)) == int(entry["bound_bp"])
        for cap in (25, 50, 100, 200, 500, 1000):
            delta = D(cap) / 10000
            boxes = {}
            for m, (tau, p, q, r) in panels1.items():
                w = p + tau * delta * D(73) / 400
                boxes[m] = (
                    (max(-delta / 15, -r / tau), min(delta / 15, (w * w - q) / tau))
                    if w >= 0
                    else (1, -1)
                )
            assert minimum(list(boxes.values())) == int(entry["miss_" + str(cap)])
            assert sum(a > b for a, b in boxes.values()) == int(entry["empty_" + str(cap)])
            yearly = sum(
                minimum([z for m, z in boxes.items() if m.startswith(str(year))])
                for year in range(2019, 2027)
            )
            assert yearly == int(entry["yearly_" + str(cap)])
            if cap == 100:
                assert minimum([z for m, z in boxes.items() if int(m[-2:]) % 3]) == int(
                    entry["nonquarter_100"]
                )
                assert minimum([z for m, z in boxes.items() if m >= "2021-01"]) == int(
                    entry["since2021_100"]
                )
    print("405 panels rebuilt by class. 50 cost specifications and 300 cap calculations agree.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    if len(sys.argv) > 1:
        RESULTS = Path(sys.argv[1])
    replay()
