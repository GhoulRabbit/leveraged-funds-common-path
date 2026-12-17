"""Check four-fund fits while maintaining positivity on the entire range [-3,3]."""

import json
import sys
from collections import Counter
from pathlib import Path

from strips import BETAS, DATA, strips
from verify import attest, exact_path, finite


def omissions(verified, file):
    subs = json.loads(Path(file).read_bytes())
    out = {}
    assert set(subs) == {k for k, v in verified.items() if v["month"][0] > 0}
    for k, (n, r) in strips().items():
        out[k] = []
        if k not in subs:
            out[k] = [(0, 0, ())] * 5
            continue
        assert len(subs[k]) == 5
        for j, w in enumerate(subs[k]):
            nodes = BETAS[:j] + BETAS[j + 1 :]
            p = r[:j] + r[j + 1 :]
            try:
                if "cash" in w:
                    sigma = finite(w, n, p, nodes)
                    assert sigma[0] <= verified[k]["month"][1]
                else:
                    exact_path(w, n, p, nodes)
                    sigma = (0, 0, ())
                out[k].append(sigma)
            except Exception:
                print("Four-node error", k, j)
                raise
    return out


if __name__ == "__main__":
    witness, omfile = sys.argv[1:3] or (DATA / "witness.json", DATA / "omissions.json")
    out = omissions(attest(witness), omfile)
    print(
        "How many omissions still fail:",
        Counter(sum(v[0] > 0 for v in row) for row in out.values()),
    )
    print(
        "Number of failures by omitted fund:",
        [sum(v[j][0] > 0 for v in out.values()) for j in range(5)],
    )
