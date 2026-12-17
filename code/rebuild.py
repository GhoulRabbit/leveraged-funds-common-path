"""Optional end-to-end replication from pinned remote inputs in a separate working directory.

Run with --raw LOCATION for the 84 original Parquet inputs, or omit that
option to start with the accession extract. All outputs are written to a new directory.
"""

import argparse
import hashlib
import shutil
import subprocess
import sys
from pathlib import Path


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def check(a, b):
    if digest(a) != digest(b):
        raise ValueError(f"Byte mismatch: {b.name}")


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--raw", type=Path)
    parser.add_argument(
        "--refit", action="store_true", help="Run the floating point witness search (NumPy)."
    )
    args = parser.parse_args()
    work = args.output.resolve()
    if (
        work == root
        or root / "code" in work.parents
        or root / "data" in work.parents
        or root / "results" in work.parents
    ):
        raise ValueError("Supply a separate output path.")
    work.mkdir(exist_ok=False, parents=True)
    dst = work / "data"
    dst.mkdir()
    shutil.copytree(root / "code", work / "code", ignore=shutil.ignore_patterns("__pycache__"))

    def run(name, *args):
        subprocess.run(
            [sys.executable, "-B", "code/" + name + ".py", *args], cwd=work, check=True
        )

    def copy(name):
        shutil.copyfile(root / "data" / name, dst / name)

    for name in ("manifest.json", "funds.csv", "sessions.csv"):
        copy(name)
    if args.raw:
        from extract import extract

        (dst / "filings.csv").write_bytes(extract(args.raw.resolve()))
        check(root / "data/filings.csv", dst / "filings.csv")
        print("675 filings extracted byte for byte.", flush=True)
    else:
        copy("filings.csv")
    files = ("witness.json", "profile.json", "omissions.json", "precision.json")
    if args.refit:
        run("construct", dst / files[0], dst / files[1])
        run("subsets", dst / files[0], dst / files[2])
        run("precision", dst / files[0], dst / files[3])
        changes = [name for name in files if digest(dst / name) != digest(root / "data" / name)]
        print("Changed floating point witness files:", changes, flush=True)
    else:
        for name in files:
            copy(name)
    run("results")
    run("crosscheck")
    for q in sorted((root / "results").iterdir()):
        if q.is_file():
            check(q, work / "results" / q.name)
    print("All exhibits match byte for byte.", flush=True)
    shutil.copyfile(root / "paper.tex", work / "paper.tex")


if __name__ == "__main__":
    main()
