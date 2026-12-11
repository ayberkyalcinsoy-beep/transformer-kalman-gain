"""Keep the ADS-B points around Paris from the downloaded adsb.lol days (Phase 6 addendum).

    .venv\\Scripts\\python -I scripts/extract_adsblol.py                 # every day of the config
    .venv\\Scripts\\python -I scripts/extract_adsblol.py --days 2026-11-18

Run it with -I: the archive is downloaded data, and -I keeps Python from importing anything
from the current folder. Every part is first checked against the size and SHA-256 of the
config; a part that differs stops its day. The tar is then read as a stream (nothing is
written to disk, nothing in it is run) and every trace goes through the rules of
kalman_tracking.realdata.adsblol. One file per day: the raw points of the kept pieces, in the
format of scripts/export_traffic_samples.py, with the counts and the part digests in its
metadata.
"""

import argparse
import hashlib
import sys
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

from kalman_tracking.experiments.config import load_yaml, require
from kalman_tracking.realdata.adsblol import (
    SOURCE,
    Region,
    decode_trace,
    flights_of_trace,
    iter_traces,
)
from kalman_tracking.realdata.raw import RawFlights, save_raw_flights

ROOT = Path(__file__).resolve().parents[1]


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 24), b""):
            digest.update(chunk)
    return digest.hexdigest()


def extract_day(day: str, settings: dict[str, Any]) -> tuple[str, dict[str, int], float]:
    """Check the parts of one day, read its traces and write its file; returns the counts."""
    started = time.perf_counter()
    raw_dir = ROOT / settings["raw_dir"] / day
    parts = settings["days"][day]
    paths = []
    for part in parts:
        path = raw_dir / part["name"]
        if not path.exists():
            raise FileNotFoundError(f"{path} is missing; download {day} first")
        size, digest = path.stat().st_size, sha256_of(path)
        if size != int(part["bytes"]) or digest != part["sha256"]:
            raise ValueError(f"{path}: {size} bytes, sha256 {digest}; the config says otherwise")
        paths.append(path)
    region = Region(**{key: float(value) for key, value in settings["region"].items()})
    sources = list(settings["source_types"])
    counts: Counter = Counter()
    flights = []
    for _, content in iter_traces(paths):
        try:
            trace = decode_trace(content)
        except (ValueError, OSError, EOFError):  # bad JSON, bad or cut gzip
            counts.update(unreadable=1)
            continue
        flights.extend(flights_of_trace(trace, day, region, sources, counts))
    metadata = {
        "source": SOURCE,
        "repository": settings["repository"],
        "day": day,
        "parts": [dict(part) for part in parts],
        "region": dict(settings["region"]),
        "source_types": sources,
        "counts": dict(sorted(counts.items())),
    }
    target = ROOT / settings["output"].format(day=day)
    save_raw_flights(RawFlights.from_flights(flights, metadata), target)
    return day, dict(counts), time.perf_counter() - started


def main() -> int:
    parser = argparse.ArgumentParser(description="Keep the ADS-B points around Paris.")
    parser.add_argument("--config", default="configs/realdata_adsblol.yaml")
    parser.add_argument("--days", nargs="+", help="days to extract (default: all)")
    parser.add_argument("--workers", type=int, default=4, help="days read at the same time")
    args = parser.parse_args()
    settings = dict(require(load_yaml(ROOT / args.config), "adsblol"))
    days = args.days or list(settings["days"])
    unknown = [day for day in days if day not in settings["days"]]
    if unknown:
        parser.error(f"unknown days: {', '.join(unknown)}")
    with ProcessPoolExecutor(max_workers=min(args.workers, len(days))) as pool:
        for day, counts, seconds in pool.map(extract_day, days, [settings] * len(days)):
            print(
                f"{day}: {counts.get('traces', 0)} traces, {counts.get('traces_kept', 0)} with "
                f"points kept, {counts.get('pieces_kept', 0)} pieces, "
                f"{counts.get('points_kept', 0)} points kept, {seconds:.0f} s",
                flush=True,
            )
    return 0


if __name__ == "__main__":
    sys.exit(main())
