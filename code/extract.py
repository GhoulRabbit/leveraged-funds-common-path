"""From the pinned Form N-PORT tables, extract the original returns for 25 series."""

import csv
import hashlib
import io
import sys
from decimal import Decimal
from pathlib import Path

from download import check

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"


def encode(rows):
    f = io.StringIO()
    w = csv.writer(f, lineterminator="\n")
    w.writerows(rows)
    return f.getvalue().encode("utf8")


def extract(loc):
    import duckdb

    if not __debug__:
        raise RuntimeError("Enable assertions.")
    check(loc)
    con = duckdb.connect(":memory:", config={"threads": 1})
    funds = {
        r["series_id"]: r
        for r in csv.DictReader((DATA / "funds.csv").read_text("utf8").splitlines())
    }
    result = [
        (
            "vintage",
            "accession",
            "filing_date",
            "type",
            "report_date",
            "series_id",
            "class_id",
            "series_name",
            "month1",
            "month2",
            "month3",
        )
    ]

    for quarter in [
        str(y) + "q" + str(q)
        for y in range(2019, 2027)
        for q in range(1, 5)
        if (2019, 4) <= (y, q) <= (2026, 3)
    ]:
        for table in ("SUBMISSION", "FUND_REPORTED_INFO", "MONTHLY_TOTAL_RETURN"):
            con.read_parquet(str(loc / (table + "_" + quarter + ".parquet"))).create_view(
                table, replace=True
            )
        res = con.execute(
            """SELECT s.accession_number, s.filing_date, s.sub_type, s.report_date,
                            f.series_id, m.class_id, f.series_name, m.monthly_total_return1,
                            m.monthly_total_return2, m.monthly_total_return3
                            FROM submission s JOIN fund_reported_info f USING(accession_number)
                            LEFT JOIN monthly_total_return m USING(accession_number)
                            WHERE f.series_id in (select unnest(?))
                            ORDER BY f.series_id, s.report_date, s.filing_date, s.accession_number""",
            [list(funds)],
        ).fetchall()
        for row in res:
            assert all(v is not None for v in row), row
            assert row[5] == funds[row[4]]["class_id"], row
            assert all(isinstance(v, Decimal) for v in row[-3:]), row
            result.append(
                [quarter, *map(str, row[:-3]), *(format(v, ".12f") for v in row[-3:])]
            )

    con.close()
    return encode(result)


if __name__ == "__main__":
    p = Path(sys.argv[1])
    by = extract(p)
    assert by == (DATA / "filings.csv").read_bytes()
    print("Extract reproduced.", hashlib.sha256(by).hexdigest())
