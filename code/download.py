"""Reconstitute the three N-PORT tables at a fixed CC0 Parquet revision."""

import hashlib
import json
import sys
import time
from pathlib import Path
from urllib.request import Request, urlopen

REVISION = "a9ace4083d364415e6e558c3514d9e6aa3519519"
ROOT = "https://huggingface.co/datasets/trader298/sec-nport/resolve/" + REVISION + "/"
MANIFEST = Path(__file__).resolve().parents[1] / "data/manifest.json"


def check(folder, fetch=False):
    files = json.loads(MANIFEST.read_bytes())
    if len(files) != 84:
        raise ValueError("Incomplete input manifest")
    for name, spec in files.items():
        target = folder / name
        if not target.is_file():
            if not fetch:
                raise FileNotFoundError(target)
            for attempt in range(4):
                try:
                    req = Request(
                        ROOT + spec["path"],
                        headers={"User-Agent": "CommonPath-Replication/1.0"},
                    )
                    with urlopen(req, timeout=120) as stream:
                        body = stream.read(spec["bytes"] + 1)
                    if (
                        len(body) != spec["bytes"]
                        or hashlib.sha256(body).hexdigest() != spec["sha256"]
                    ):
                        raise ValueError(f"Unexpected download for {name}")
                    with target.open("xb") as fh:
                        fh.write(body)
                    break
                except (TimeoutError, OSError, ValueError):
                    if attempt >= 3 or target.exists():
                        raise
                    time.sleep(2 ** (attempt + 1))
        if (
            target.stat().st_size != spec["bytes"]
            or hashlib.sha256(target.read_bytes()).hexdigest() != spec["sha256"]
        ):
            raise ValueError(f"Input mismatch for {name}")
    print("Verified 84 source files.")


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    check(folder, fetch=True)
