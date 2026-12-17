"""Create the compact data file used by the optional offline panel explorer."""

import csv
import json
import sys
from decimal import Decimal as D
from pathlib import Path


def dataset(folder):
    result = {}
    tags = ("m3", "m2", "m1", "p2", "p3")
    with (folder / "panels.csv").open(encoding="utf8", newline="") as stream:
        for z in csv.DictReader(stream):

            def interval(name):
                a, b = z[name + "_lo"], z[name + "_hi"]
                if D(a) == D(b) == 0:
                    return "0"
                assert D(a) > 0 and D(b) >= D(a)
                return a + "–" + b

            group = result.setdefault(z["group"], {})
            assert z["month"] not in group
            group[z["month"]] = [
                int(z["resets"]),
                int(z["minimum"]) if z["minimum"] else None,
                interval("month"),
                interval("all"),
                [format((D(z["gross_" + t]) - 1) * 100, ".6f") for t in tags],
                [interval("omit_" + t) for t in tags],
            ]
    assert len(result) == 5 and all(len(v) == 81 for v in result.values())
    return (
        "window.pathData="
        + json.dumps(result, ensure_ascii=True, separators=(",", ":"))
        + ";\n"
    )


if __name__ == "__main__":
    base = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(__file__).resolve().parents[1] / "results"
    )
    (base / "panels.js").write_bytes(dataset(base).encode("ascii"))
