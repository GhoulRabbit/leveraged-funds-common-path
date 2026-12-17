"""Optional cross-check using the dates in the Kenneth R. French daily three-factor CSV ZIP."""

import re
import sys
import zipfile
from collections import Counter

from trading import check_sessions


def check(source):
    with zipfile.ZipFile(source) as archive:
        files = [
            f
            for f in archive.namelist()
            if f.lower().endswith(".csv") and not f.startswith("__")
        ]
        if len(files) != 1:
            raise ValueError("Choose the daily three-factor CSV archive.")
        ymd = re.findall(rb"^\s*(\d{8}),", archive.read(files[0]), re.M)
    months = check_sessions()
    dates = [d.decode("ascii") for d in ymd if "201909" <= d[:6].decode("ascii") <= "202605"]
    assert (
        len(dates) == len(set(dates)) and Counter(x[:4] + "-" + x[4:6] for x in dates) == months
    )
    print(len(dates), "distinct days, every monthly count matches.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    check(sys.argv[1])
