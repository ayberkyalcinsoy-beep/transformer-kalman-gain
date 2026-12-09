"""Export the raw points of the traffic sample flights (Phase 6, the first step of the real data).

Runs in the real-data environment, which has traffic 2.13 (requirements-real.txt), and needs
no download: the sample flights come with the traffic package.

    .venv-real\\Scripts\\python scripts/export_traffic_samples.py

The main environment then builds the real sets from the file it writes:
scripts/build_real_data.py.
"""

import argparse
import hashlib
import sys
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import yaml  # noqa: E402

from kalman_tracking.realdata.raw import (  # noqa: E402
    KNOT_MPS,
    FlightPoints,
    RawFlights,
    save_raw_flights,
)

EPOCH = pd.Timestamp("1970-01-01", tz="UTC")


def column(data: pd.DataFrame, name: str, scale: float = 1.0) -> np.ndarray:
    """A column as floats, NaN where missing (booleans become 0 and 1)."""
    if name not in data:
        return np.full(len(data), np.nan)
    values = pd.to_numeric(data[name].astype("object"), errors="coerce")
    return values.to_numpy(dtype=float, na_value=np.nan) * scale


def text(value: object) -> str:
    return value if isinstance(value, str) else ""


def export(samples: list[str]) -> RawFlights:
    import traffic
    import traffic.data.samples as sample_package
    from traffic.core import Traffic

    root = Path(sample_package.__file__).parent
    flights = []
    for source in samples:
        collection = Traffic.from_file(root / f"{source}.json.gz")
        for index, flight in enumerate(collection):
            data = flight.data.sort_values("timestamp", kind="stable")
            # The flag comes as booleans or 0/1, with gaps; a missing flag is not "on the ground".
            onground = np.nan_to_num(column(data, "onground"), nan=0.0) != 0.0
            flights.append(
                FlightPoints(
                    flight_id=f"{source}#{index}",
                    source=source,
                    icao24=text(flight.icao24),
                    callsign=text(flight.callsign),
                    time_s=((data["timestamp"] - EPOCH) / pd.Timedelta(seconds=1)).to_numpy(float),
                    latitude_deg=column(data, "latitude"),
                    longitude_deg=column(data, "longitude"),
                    altitude_ft=column(data, "altitude"),
                    groundspeed_mps=column(data, "groundspeed", KNOT_MPS),
                    track_deg=column(data, "track"),
                    onground=onground,
                )
            )
        print(f"{source}: {index + 1} flights")
    metadata = {
        "source": "traffic sample flights",
        "traffic_version": traffic.__version__,
        "pandas_version": pd.__version__,
        "samples": samples,
    }
    return RawFlights.from_flights(flights, metadata)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("--config", default="configs/realdata.yaml")
    args = parser.parse_args()
    config = yaml.safe_load((ROOT / args.config).read_text(encoding="utf-8"))
    warnings.filterwarnings("ignore", category=FutureWarning)
    raw = export(list(config["traffic_samples"]))
    target = ROOT / config["raw"]["traffic_samples"]
    content = save_raw_flights(raw, target)
    print(
        f"{raw.n_flights} flights, {int(raw.offsets[-1])} points -> "
        f"{target.relative_to(ROOT).as_posix()} ({len(content) / 1e6:.1f} MB, "
        f"sha256 {hashlib.sha256(content).hexdigest()[:16]}...)"
    )


if __name__ == "__main__":
    main()
