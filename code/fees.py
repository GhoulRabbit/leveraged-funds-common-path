"""Necessary restrictions on time-invariant fund-level costs, in annual log basis points.

Relax the exact path set to the curvature inequality, then project each month
onto a scalar interval. Endpoints are outer, even after rounding and slippage.
"""

from calendar import monthrange
from fractions import Fraction as Q
from itertools import combinations
from math import prod

from check_precision import DELTA
from strips import BETAS, strips
from verify import P, log_bounds


def direction(degree):
    items = list(combinations(range(5), degree + 1))
    return tuple(
        -sum(Q(1, prod(BETAS[i] - BETAS[j] for j in s if j != i)) for s in items if i in s)
        / len(items)
        for i in range(5)
    )


T, H = direction(2), direction(4)
KT, KH = (sum(x for x in z if x > 0) for z in (T, H))
assert (KT, KH) == (Q(73, 400), Q(1, 15))
for w in T, H:
    assert sum(w) == sum(b * x for b, x in zip(BETAS, w)) == 0


def exposure(k, n, clock):
    if clock == "sessions":
        return Q(n, 252)
    assert clock == "calendar"
    return Q(monthrange(int(k[3:7]), int(k[-2:]))[1], 365)


def enclosure(w, boxes):
    terms = [[a * x, b * x] for (a, b), x in zip(boxes, w)]
    return sum(min(z) for z in terms), sum(max(z) for z in terms)


def transforms(sample, noise, clock, rounding=True):
    assert Q(noise) >= 0
    tol = Q(log_bounds(1 + Q(noise) / 10000)[1], P)
    delta = DELTA if rounding else 0
    vals = {}
    for k, (n, r) in sample.items():
        boxes = [
            (Q(log_bounds(g - delta)[0], P) - tol, Q(log_bounds(g + delta)[1], P) + tol)
            for g in r
        ]
        vals[k] = (exposure(k, n, clock), enclosure(T, boxes)[1], *enclosure(H, boxes))
    return vals


def constraints(vals, d, bounded=True):
    # All scalars here are in log-return units (annual for d and h).
    out = {}
    for k, (tau, t, hlo, hhi) in vals.items():
        top = t + tau * KT * d
        l, r = -hhi / tau, (top**2 - hlo) / tau
        if bounded:
            l = max(l, -KH * d)
            r = min(r, KH * d)
        out[k] = (l, r) if top >= 0 and l <= r else None
    return out


def unavoidable(boxes, check=False):
    # Start events precede ends, as all intervals are closed.
    events = sorted(
        event for item in boxes.values() if item for event in [(item[0], -1), (item[1], 1)]
    )
    count = best = 0
    for pos, sign in events:
        count -= sign
        best = max(best, count)
    assert count == 0
    if events and check:
        # A maximum occurs at a left endpoint. Recount by direct inclusion.
        pairs = [v for v in boxes.values() if v]
        assert best == max(sum(a <= x <= b for a, b in pairs) for x, _ in pairs)
    return len(boxes) - best


def pair_bound(vals):
    # Deliberately drop the independent cap on H(d): just two months
    # and the range bound on T(d) are sufficient for the reported result.
    def compatible(bps):
        return unavoidable(constraints(vals, Q(bps, 10000), False)) == 0

    l, r = 0, 20000
    if compatible(0):
        return (0, "", "")
    assert compatible(r)
    while r > l + 1:
        m = (l + r) // 2
        if compatible(m):
            r = m
        else:
            l = m
    boxes = constraints(vals, Q(l, 10000), False)
    assert all(boxes.values())
    i = max(boxes, key=lambda k: boxes[k][0])
    j = min(boxes, key=lambda k: boxes[k][1])
    assert boxes[i][0] > boxes[j][1]
    return (l, i, j)


def run():
    raw = strips()
    for clock in ("calendar", "sessions"):
        for tol in ("0", "0.1", "0.5", "1", "2"):
            for group in sorted({k[:2] for k in raw}):
                sample = {k: v for k, v in raw.items() if k.startswith(group)}
                vals = transforms(sample, tol, clock)
                b, i, j = pair_bound(vals)
                out = dict(
                    clock=clock,
                    noise_bp=tol,
                    group=group,
                    bound_bp=b,
                    lower_month=i,
                    upper_month=j,
                )
                for span in (25, 50, 100, 200, 500, 1000):
                    boxes = constraints(vals, Q(span, 10000))
                    count = unavoidable(boxes, True)
                    yearwise = sum(
                        unavoidable({k: v for k, v in boxes.items() if k[3:7] == y}, True)
                        for y in {k[3:7] for k in boxes}
                    )
                    assert count >= yearwise >= sum(v is None for v in boxes.values())
                    if span == 100:
                        rest = {k: v for k, v in boxes.items() if int(k[-2:]) % 3 != 0}
                        assert len(rest) == 54
                        out["nonquarter_100"] = unavoidable(rest, True)
                        rest = {k: v for k, v in boxes.items() if k[3:7] >= "2021"}
                        assert len(rest) == 65
                        out["since2021_100"] = unavoidable(rest, True)
                    out["yearly_" + str(span)] = yearwise
                    out["miss_" + str(span)] = count
                    out["empty_" + str(span)] = sum(v is None for v in boxes.values())
                yield out


if __name__ == "__main__":
    for row in run():
        if row["clock"] == "calendar" and row["noise_bp"] in ("0", "0.5", "1"):
            print(
                *(
                    v
                    for k, v in row.items()
                    if k
                    in (
                        "group",
                        "noise_bp",
                        "bound_bp",
                        "lower_month",
                        "upper_month",
                        "miss_100",
                        "yearly_100",
                        "miss_500",
                        "empty_500",
                    )
                )
            )
