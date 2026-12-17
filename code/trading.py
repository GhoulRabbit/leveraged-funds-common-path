"""US stock-market reset counts, September 2019 through May 2026."""

import csv
from calendar import monthrange
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

EASTER = {
    2019: (4, 21),
    2020: (4, 12),
    2021: (4, 4),
    2022: (4, 17),
    2023: (4, 9),
    2024: (3, 31),
    2025: (4, 20),
    2026: (4, 5),
}


def sessions():
    counts = {}
    day = timedelta(days=1)

    def observed(d):
        return d - day if d.weekday() == 5 else d + day if d.weekday() == 6 else d

    for y in range(2019, 2027):

        def wd(m, w, k):
            a = [
                date(y, m, d)
                for d in range(1, 1 + monthrange(y, m)[1])
                if date(y, m, d).weekday() == w
            ]
            return a[k - 1] if k > 0 else a[k]

        h = {
            observed(date(y, 1, 1)),
            wd(1, 0, 3),
            wd(2, 0, 3),
            date(y, *EASTER[y]) - 2 * day,
            wd(5, 0, -1),
            observed(date(y, 7, 4)),
            wd(9, 0, 1),
            wd(11, 3, 4),
            observed(date(y, 12, 25)),
        }
        if y >= 2022:
            h.add(observed(date(y, 6, 19)))
        if y == 2025:
            h.add(date(y, 1, 9))
        for m in range(1, 13):
            month = f"{y:04}-{m:02}"
            if not "2019-09" <= month <= "2026-05":
                continue
            counts[month] = sum(
                1
                for i in range(1, monthrange(y, m)[1] + 1)
                if date(y, m, i).weekday() < 5 and date(y, m, i) not in h
            )
    return counts


def check_sessions():
    f = Path(__file__).resolve().parents[1] / "data/sessions.csv"
    counts = {
        r["month"]: int(r["resets"]) for r in csv.DictReader(f.read_text("utf8").splitlines())
    }
    assert sessions() == counts and len(counts) == 81 and counts["2025-01"] == 20
    return counts


if __name__ == "__main__":
    print("Reset counts checked:", Counter(check_sessions().values()))
