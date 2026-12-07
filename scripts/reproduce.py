"""Replay the backtest in isolated storage and compare it with the paper artifacts."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from shutil import copytree, ignore_patterns
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.request import Request, urlopen
from zipfile import ZipFile

import pandas as pd

from verify_results import REPRO, verify


def load_inputs(directory, manifest, archive):
    raw_dir = directory / "raw"
    raw_dir.mkdir()
    for item in manifest:
        ticker = item["symbol"]
        prefix = "tencent-unadj" if ticker.isdecimal() else "nasdaq"
        filename = f"{prefix}-{ticker}.json"
        if archive is None:
            request = Request(item["endpoint"], headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"})
            with urlopen(request, timeout=30) as response:
                data = response.read()
        else:
            data = archive.read(f"raw/{filename}")
            if sha256(data).hexdigest() != item["raw_sha256"]:
                raise ValueError(f"Raw snapshot checksum differs for {ticker}.")
        (raw_dir / filename).write_bytes(data)


def run_at(directory, *command):
    subprocess.run([sys.executable, *command], cwd=directory, check=True)


def check_prices(directory, manifest):
    for item in manifest:
        ticker = item["symbol"]
        raw = (directory / "data" / f"{ticker}.csv").read_bytes()
        canonical = raw.replace(b"\r\n", b"\n")
        checksums = {sha256(value).hexdigest() for value in (canonical, canonical.replace(b"\n", b"\r\n"))}
        if item["csv_sha256"] not in checksums:
            raise ValueError(f"Normalized prices differ from the archived inputs for {ticker}. Use the archived snapshots for an exact replay.")


def replay(args):
    manifest = json.loads((REPRO / "data" / "sources.json").read_text(encoding="utf-8"))
    with TemporaryDirectory(prefix="chronos-etf-") as temp:
        root = Path(temp) / "reproducibility"
        copytree(REPRO, root, ignore=ignore_patterns("raw", "__pycache__", "*.safetensors", "*.download"))
        if args.input_archive:
            with ZipFile(args.input_archive) as archive:
                load_inputs(root, manifest, archive)
        else:
            load_inputs(root, manifest, None)
        run_at(root, "-c", "from run import prepare; prepare()")
        check_prices(root, manifest)
        run_at(root, "run.py", "--reuse")
        run_at(root, "analysis_addendum.py", "--output", "check-diagnostics.csv")

        for expected in sorted((REPRO / "build").glob("*.csv")):
            actual = root / "build" / expected.name
            pd.testing.assert_frame_equal(pd.read_csv(expected), pd.read_csv(actual), atol=1e-9, rtol=1e-9)
        pd.testing.assert_frame_equal(
            pd.read_csv(REPRO / "supplemental-diagnostics.csv"),
            pd.read_csv(root / "check-diagnostics.csv"),
            atol=1e-12, rtol=1e-12,
        )
        verify(root)
        if args.figures:
            run_at(root, "english_figures.py", "--output-dir", str(args.figures.resolve()))
        print("Backtest, normalized inputs, and supplemental diagnostics match the archived results.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--input-archive", type=Path, help="ZIP containing the eight original provider responses")
    source.add_argument("--fetch", action="store_true", help="read the recorded provider endpoints")
    parser.add_argument("--figures", type=Path, help="optional output directory for all nine quantitative figures")
    replay(parser.parse_args())
