"""Optional check against a separately held issuer Historical NAV file.

The NAV product omits distributions. Do not equate it to total return.
Print counts and differences only. No NAV observations enter the estimates.
"""

import csv
import math
import sys
from datetime import datetime
from fractions import Fraction as Q

from strips import BETAS, rows, strips


def audit(source):
    funds = {
        r["ticker"]: (r["group"], BETAS.index(int(r["lambda"]))) for r in rows("funds.csv")
    }
    v = strips()
    seen = {}
    with open(source, encoding="latin1", newline="") as stream:
        for row in csv.DictReader(stream):
            t = row["Ticker"]
            if t not in funds:
                continue
            d = datetime.strptime(row["Date"], "%m/%d/%Y").date().isoformat()
            k = funds[t][0] + "_" + d[:7]
            if k in v:
                seen.setdefault((k, t), []).append((d, Q(row["NAV"]), Q(row["Prior NAV"])))
    assert len(seen) == 2025
    counts = {}
    for (k, t), observations in sorted(seen.items()):
        n, g = v[k]
        assert len(observations) == len(set(o[0] for o in observations)) == n, (k, t)
        observations.sort()
        assert all(x[1] == y[2] for x, y in zip(observations, observations[1:]))
        net = math.prod(a / b for d, a, b in observations)
        difference = (net - g[funds[t][1]]) * 10000
        if k == "MC_2022-01":
            print(k, t, "NAV change less filing return in bp", format(float(difference), ".6f"))
        counts[k] = max(counts.get(k, 0), abs(difference))
    print(len(seen), "counts and links checked.")
    print(sum(z < Q(1, 10) for z in counts.values()), "panels within 0.1 bp at all five nodes.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    audit(sys.argv[1])
