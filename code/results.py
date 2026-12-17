"""Run independent checks and regenerate all numerical exhibits. Python 3.12, standard library."""

import csv
import io
import json
import sys
from collections import Counter
from fractions import Fraction as Q
from math import prod
from pathlib import Path

from benchmarks import gap
from check_precision import certify_boxes
from check_subsets import omissions
from fees import exposure
from fees import run as fee_audit
from strips import BETAS, DATA, rows, strips
from verify import BASE, P, U, attest, finite, log_bounds, shocks

LABELS = {
    "DJ": "DJIA",
    "MC": "S\\&P MidCap 400",
    "ND": "Nasdaq-100",
    "RU": "Russell 2000",
    "SP": "S\\&P 500",
}
TAG = ("m3", "m2", "m1", "p2", "p3")
OUT = DATA.parent / "results"


def save(name, s):
    (OUT / name).write_bytes(s.encode("utf8"))


def emit(name, items):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(items[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(items)
    save(name + ".csv", buf.getvalue())


def tex(name, table):
    save(name + ".tex", "".join(" & ".join(map(str, row)) + r" \\" + "\n" for row in table))


def pretty(q, places=3):
    # Round a rational to the nearest decimal, ties to even.
    v = round(q * 10**places)
    a, b = divmod(abs(v), 10**places)
    return ("-" if v < 0 else "") + str(a) + ("." + str(b).zfill(places) if places else "")


def fmt(interval, places=3):
    a, b = interval[:2]
    l = pretty(Q(a, BASE), places)
    h = pretty(Q(b, BASE), places)
    if l != h:
        return fmt(interval, places - 1)
    return l


def tagged(name, interval, cols):
    for a, b in zip(("lo", "hi"), interval):
        cols[name + "_" + a] = pretty(Q(b, BASE), 7)


def above(z, cut=0):
    assert z[0] > cut * BASE or z[1] <= cut * BASE, (z, cut)
    return z[0] > cut * BASE


def pct(values, percent):
    # Order statistic at ceil(N*percent/100).
    rank = (len(values) * percent + 99) // 100 - 1
    return tuple(sorted(z[i] for z in values)[rank] for i in (0, 1))


def spread(k, n, fit):
    # Annual log basis points on a 365-day basis. Outward enclosure.
    l = Q(log_bounds(1 + Q(fit[0], U))[0], P)
    h = Q(log_bounds(1 + Q(fit[1], U))[1], P)
    x = 20000 * BASE / exposure(k, n, "calendar")
    return int(l * x), -(-h * x // 1)


def witness_errors(w, gross):
    c = Q(w["cash"])
    path = shocks(w["shocks"])
    out = []
    for b, y in zip(BETAS, gross):
        l, h = log_bounds(y / (c * prod((1 + b * t) ** m for t, m in path)))
        assert pretty(Q(l * 10000, P), 6) == pretty(Q(h * 10000, P), 6)
        out.append(pretty(Q(l * 10000, P), 6))
    return out


def get_profile(raw, verified):
    key = "SP_2020-03"
    n, r = raw[key]
    assert n == 22 and verified[key]["first"] == 34
    obj = json.loads((DATA / "profile.json").read_bytes())
    assert set(map(int, obj)) == set(range(3, 34))
    spans = {i: finite(obj[str(i)], i, r) for i in range(3, 34)}
    spans[34] = (0, 0, ())
    assert spans[n] == verified[key]["month"]
    assert spans[33] == verified[key]["before"]
    sheet = []
    for i, z in spans.items():
        if i > 3:
            assert z[1] < spans[i - 1][0]
        row = {"sessions": i}
        tagged("error", z, row)
        if i < 34:
            b = obj[str(i)]
            row["multiplicities"] = " ".join(str(u[1]) for u in b["shocks"])
            row.update(zip(TAG, witness_errors(b, r)))
        sheet.append(row)
    emit("profile", sheet)
    return spans


def inputs():
    raw = strips()
    obj = json.loads((DATA / "witness.json").read_bytes())
    verified = attest(DATA / "witness.json")
    bounds = certify_boxes(DATA / "witness.json", DATA / "precision.json")
    subsets = omissions(verified, DATA / "omissions.json")
    assert len(raw) == 405 and len(bounds) == 32
    export = []
    for k, (n, r) in raw.items():
        w = verified[k]
        rec = dict(group=k[:2], month=k[3:], resets=n)
        for s, g in zip(TAG, r):
            assert (g * 10**8).denominator == 1
            rec["gross_" + s] = pretty(g, 8)
        w["hull"], w["quad"] = gap(r)
        w["spread"] = spread(k, n, w["month"])
        w["penalty"] = (max(0, w["month"][0] - w["all"][1]), w["month"][1] - w["all"][0])
        assert w["penalty"][1] >= 0
        assert w["month"][1] >= w["hull"][0] and w["all"][1] >= w["hull"][0]
        assert w["quad"][1] >= w["all"][0]
        w["sub"] = subsets[k]
        for label in ("hull", "quad", "month", "all", "penalty", "spread"):
            tagged(label, w[label], rec)
        for s, z in zip(TAG, w["sub"]):
            tagged("omit_" + s, z, rec)
        rec["minimum"] = w.get("first", "")
        rec["rounding_min"], rec["rounding_max"] = bounds.get(k, ("", ""))
        if "before" in w:
            tagged("previous", w["before"], rec)
        else:
            rec.update(previous_lo="", previous_hi="")
        if "month" in obj[k]:
            rec["blocks"] = " ".join(str(t[1]) for t in obj[k]["month"]["shocks"])
            rec["blocking_subset"] = " ".join(str(BETAS[i]) for i in w["month"][2])
            e = witness_errors(obj[k]["month"], r)
        else:
            rec["blocks"] = rec["blocking_subset"] = ""
            e = ["0.000000"] * 5
        rec.update(zip(["err_" + s for s in TAG], e))
        export.append(rec)
    emit("panels", export)
    return raw, obj, verified, bounds


def exhibits(raw, obj, v, bounds):
    sample = [*v.values()]

    def stat(items):
        return [
            sum(above(z) for z in items),
            sum(above(z, 1) for z in items),
            *[fmt(pct(items, p)) for p in (50, 90, 100)],
        ]

    models = {
        "hull": "Concave log",
        "quad": "Quadratic log",
        "month": "Session count",
        "all": "Any finite count",
    }
    tex("models", [[label, *stat([w[q] for w in sample])] for q, label in models.items()])
    board = []
    funds = rows("funds.csv")
    for q, label in LABELS.items():
        ids = [a for a in funds if a["group"] == q]
        assert tuple(int(a["lambda"]) for a in ids) == BETAS
        board.append([label, *[a["ticker"] for a in ids]])
    tex("families", board)
    table = []
    for label, keys in [(g, [k for k in v if k[:2] == g]) for g in LABELS] + [
        ("First 78 months", [k for k in v if k[3:] < "2026-03"]),
        ("Last 3 months", [k for k in v if k[3:] >= "2026-03"]),
        ("All", list(v)),
    ]:
        a = [v[k] for k in keys]
        pos = [w for w in a if above(w["month"])]
        table.append(
            [
                LABELS.get(label, label),
                len(keys),
                len(pos),
                sum(above(w["all"]) for w in a),
                sum(above(w["month"], 1) for w in a),
                sum(not any(above(z) for z in w["sub"]) for w in pos),
                fmt(pct([w["month"] for w in a], 50)),
            ]
        )
    tex("groups", table)
    table = []
    for cut in ("0", "0.1", "0.5", "1", "2", "5"):
        q = Q(cut)
        c = Counter(sum(above(z, q) for z in w["sub"]) for w in sample if above(w["month"], q))
        table.append([cut, sum(c.values()), *[c[i] for i in range(6)]])
    tex("holdout", table)
    table = []
    for k, w in v.items():
        if "first" not in w or not above(w["month"]):
            continue
        l, h = bounds[k]
        table.append(
            [
                k[:2],
                k[3:],
                raw[k][0],
                fmt(w["month"], 5),
                w["first"],
                fmt(w["before"], 5),
                l if l == h else f"{l}--{h}",
            ]
        )
    assert len(table) == 6
    tex("extra", table)
    cases = []
    for k in ["SP_2020-03", "SP_2022-10", "MC_2022-01"]:
        w = obj[k]["month"]
        r = raw[k][1]
        cases.append([k[:2] + " " + k[3:], *[pretty((g - 1) * 100, 6) for g in r]])
        cases.append(["Log residual", *[pretty(Q(z), 3) for z in witness_errors(w, r)]])
    tex("cases", cases)
    cost = list(fee_audit())
    emit("charges", cost)
    charges = {(v["group"], v["noise_bp"]): v for v in cost if v["clock"] == "calendar"}
    board = []
    for g in LABELS:
        a, b = charges[g, "0"], charges[g, "1"]
        assert a["lower_month"] == b["lower_month"] and a["upper_month"] == b["upper_month"]
        board.append(
            [
                g,
                a["lower_month"][3:],
                a["upper_month"][3:],
                a["bound_bp"],
                b["bound_bp"],
                a["miss_100"],
                b["miss_100"],
                b["yearly_100"],
            ]
        )
    tex("pair", board)
    board = []
    for clock in ("calendar", "sessions"):
        for tol in ("0", "0.1", "0.5", "1", "2"):
            c = [a for a in cost if a["clock"] == clock and a["noise_bp"] == tol]
            assert len(c) == 5
            board.append(
                [
                    clock.capitalize(),
                    tol,
                    *[
                        sum(z[q] for z in c)
                        for q in (
                            "miss_50",
                            "miss_100",
                            "miss_500",
                            "yearly_100",
                            "nonquarter_100",
                            "since2021_100",
                        )
                    ],
                ]
            )
    tex("sensitivity", board)
    summary = {}
    for metric in ("month", "all", "penalty", "spread"):
        z = [w[metric] for w in sample]
        summary[metric] = {str(p): fmt(pct(z, p), 5) for p in (50, 90, 95, 100)}
        summary[metric]["above"] = {
            str(q): sum(above(w, q) for w in z)
            for q in (
                (10, 25, 50, 100, 200, 500)
                if metric == "spread"
                else (Q(1, 10), Q(1, 2), 1, 2, 5)
            )
        }
    summary["all_positive_blocks"] = dict(
        Counter(len(v["all"]["shocks"]) for v in obj.values() if "all" in v)
    )
    summary["max_jump_count"] = max(
        sum(t[1] for t in v["all"]["shocks"]) for v in obj.values() if "all" in v
    )
    summary["daily_positive_blocks"] = dict(
        Counter(len(v["month"]["shocks"]) for v in obj.values() if "month" in v)
    )
    summary["quadratic_smaller"] = sum(w["quad"][1] < w["month"][0] for w in sample)
    summary["daily_smaller"] = sum(w["quad"][0] > w["month"][1] for w in sample)
    summary["omission_failures"] = [sum(above(w["sub"][j]) for w in sample) for j in range(5)]
    summary["largest_penalty"] = max(v, key=lambda k: v[k]["penalty"][0])
    save("summary.json", json.dumps(summary, sort_keys=True, indent=2) + "\n")


def profile_figure(s):
    # The line segments merely guide the eye between integer reset counts.
    a = [r"\setlength{\unitlength}{1bp}", r"\begin{picture}(448,149)"]

    def label(x, y, text, anchor=""):
        a.append(rf"\put({x:.3f},{y:.3f}){{\makebox(0,0)[{anchor}]{{{text}}}}}")

    def line(x, y, dx, dy):
        a.append(
            rf"\put({x:.3f},{y:.3f}){{\line({int(dx > 0)},{int(dy > 0)}){{{max(dx, dy):.3f}}}}}"
        )

    def graph(start, i0, ymax, ticks, marks):
        width, height = 180, 99
        xb = lambda i: start + width * (i - i0) / (34 - i0)
        yb = lambda z: 29 + height * z / ymax
        line(start, 29, 0, height)
        line(start, 29, width, 0)
        for v in marks:
            yy = yb(v)
            line(start - 3, yy, 3, 0)
            label(start - 6, yy, "$" + str(v) + "$", "r")
        for t in ticks:
            xx = xb(t)
            line(xx, 26, 0, 3)
            label(xx, 18, "$" + str(t) + "$")
        label(start, 140, r"Error (bp)", "l")
        label(start + width / 2, 3, "Resets")
        for y in range(30, 126, 5):
            line(xb(22), y, 0, 1.5)
        label(xb(22) + 4, 121, "22 sessions", "l")
        pt = None
        for i in range(i0, 35):
            x = xb(i)
            y = yb((s[i][0] + s[i][1]) / (2 * BASE))
            if pt:
                u, v = pt
                a.append(
                    rf"\qbezier({u:.3f},{v:.3f})({(x + u) / 2:.3f},{(y + v) / 2:.3f})({x:.3f},{y:.3f})"
                )
            a.append(rf"\put({x:.3f},{y:.3f}){{\circle*{{{4 if i in (22, 34) else 2.6}}}}}")
            pt = x, y

    graph(23, 3, 45, [3, 9, 15, 22, 28, 34], [0, 10, 20, 30, 40])
    graph(255, 19, 3, [19, 22, 25, 28, 31, 34], [0, 1, 2, 3])
    a.append(r"\end{picture}")
    save("figure.tex", "\n".join(a) + "\n")


def spot_checks():
    from fees import transforms

    raw = strips()
    values = []
    for l, g in zip(BETAS, raw["SP_2022-10"][1]):
        z = (
            Q("1.00121073")
            * (1 - Q("0.05457738") * l)
            * (1 + Q("0.003936903") * l) ** 19
            * (1 + Q("0.05822800") * l)
        )
        values.append(pretty(10000 * (g / z - 1), 4))
        assert Q("1.805") < 10000 * (max(g / z, z / g) - 1) < Q("1.807")
    assert values == ["-1.8058", "1.8062", "-1.8059", "1.8061", "-1.8060"]
    a = transforms(raw, 1, "calendar")
    assert a["SP_2022-06"][3] < -Q("0.00001435")
    assert a["SP_2022-01"][2] > Q("0.00001172")
    assert a["SP_2022-01"][1] < Q("0.001525")
    assert (Q("0.001525") + Q(31, 365) * Q(73, 400) * Q(2340, 10000)) ** 2 < Q(
        "0.00001172"
    ) + Q(31, 30) * Q("0.00001435")


if __name__ == "__main__":
    from explorer import dataset

    spot_checks()
    if len(sys.argv) > 1:
        OUT = Path(sys.argv[1])
    OUT.mkdir(exist_ok=True, parents=True)
    data = inputs()
    profile_figure(get_profile(data[0], data[2]))
    exhibits(*data)
    save("panels.js", dataset(OUT))
    print(
        "Checked 405 panels, 2025 omissions, 32 minimum counts, precision boxes and a reset profile."
    )
    print("Built all tables and the figure.")
