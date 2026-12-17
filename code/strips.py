"""Build one strip per benchmark and calendar month from the SEC return columns."""

import csv
from fractions import Fraction as Q
from pathlib import Path

from trading import check_sessions

DATA = Path(__file__).resolve().parents[1] / "data"
BETAS = (-3, -2, -1, 2, 3)


def rows(name):
    return list(csv.DictReader((DATA / name).read_text("utf8").splitlines()))


def strips():
    byid = {r["series_id"]: r for r in rows("funds.csv")}
    assert len(byid) == 25
    obs = {}
    dates = check_sessions()
    filings = rows("filings.csv")
    assert len(filings) == len(set(r["accession"] for r in filings)) == 675
    for r in filings:
        assert r["type"] == "NPORT-P"
        meta = byid[r["series_id"]]
        assert meta["class_id"] == r["class_id"]
        y, m = map(int, r["report_date"][:7].split("-"))
        for j in (1, 2, 3):
            k = 12 * y + (m - 1) + j - 3
            mo = f"{k // 12:04}-{k % 12 + 1:02}"
            a = obs.setdefault((meta["group"], mo), {})
            b = int(meta["lambda"])
            assert b not in a
            a[b] = 1 + Q(r["month" + str(j)]) / 100
            assert a[b] > 0
    assert len(obs) == 405 and all(set(row) == set(BETAS) for row in obs.values())
    return {
        g + "_" + mo: (dates[mo], tuple(row[b] for b in BETAS))
        for (g, mo), row in sorted(obs.items())
    }


if __name__ == "__main__":
    v = strips()
    print(len(v), v["SP_2020-03"])
