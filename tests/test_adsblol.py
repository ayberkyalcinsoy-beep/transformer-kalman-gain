"""Tests of the adsb.lol reader of the Phase 6 addendum (kalman_tracking.realdata.adsblol)."""

import gzip
import io
import json
import math
import tarfile
from collections import Counter
from pathlib import Path

import numpy as np
import pytest

from kalman_tracking.datasets.manifest import sha256_of_file
from kalman_tracking.experiments.config import load_yaml
from kalman_tracking.experiments.real_data import RealData, gap_summary
from kalman_tracking.realdata.adsblol import (
    EARTH_RADIUS_M,
    SOURCE,
    ConcatenatedFile,
    Region,
    day_bounds_s,
    decode_trace,
    flights_of_trace,
    iter_traces,
)
from kalman_tracking.realdata.raw import KNOT_MPS, FlightPoints, RawFlights, save_raw_flights

ROOT = Path(__file__).resolve().parents[1]
DAY = "2026-11-18"
DAY_START_S = day_bounds_s(DAY)[0]
PARIS = Region(48.8566, 2.3522, 200_000.0)


def point(dt, lat=48.9, lon=2.4, alt=30000, gs=400.0, track=90.0, flags=0, aircraft=None,
          source="adsb_icao"):
    return [dt, lat, lon, alt, gs, track, flags, 0, aircraft, source, alt, 0, 250, 0.0]


def trace(points, start=DAY_START_S + 3600.0, icao="3c6444"):
    return {"icao": icao, "timestamp": start, "trace": points}


def split_into_parts(content, tmp_path, cuts):
    paths, start = [], 0
    for index, stop in enumerate([*cuts, len(content)]):
        path = tmp_path / f"day.tar.a{chr(ord('a') + index)}"
        path.write_bytes(content[start:stop])
        paths.append(path)
        start = stop
    return paths


def test_the_parts_of_a_split_file_read_as_one_stream(tmp_path):
    content = bytes(range(256)) * 41
    paths = split_into_parts(content, tmp_path, [1000, 1001, 7000])
    with ConcatenatedFile(paths) as stream:
        assert stream.read() == content
    with ConcatenatedFile(paths) as stream:
        pieces = iter(lambda: stream.read(333), b"")
        assert b"".join(pieces) == content


def test_only_the_trace_files_of_the_archive_are_read(tmp_path):
    files = {
        "./traces/44/trace_full_3c6444.json": gzip.compress(json.dumps(trace([point(0.0)])).encode()),
        "./traces/0f/trace_full_~2f1a0f.json": json.dumps(trace([point(0.0)], icao="~2f1a0f")).encode(),
        "./traces/44/trace_recent_3c6444.json": b"{}",
        "./heatmap/18.bin.ttf": b"\x00" * 300,
        "./summary.json": b"{}",
    }
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w") as archive:
        for name, data in files.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            archive.addfile(info, io.BytesIO(data))
    paths = split_into_parts(buffer.getvalue(), tmp_path, [700, 1900])
    read = dict(iter_traces(paths))
    assert sorted(read) == ["./traces/0f/trace_full_~2f1a0f.json", "./traces/44/trace_full_3c6444.json"]
    assert decode_trace(read["./traces/44/trace_full_3c6444.json"])["icao"] == "3c6444"
    assert decode_trace(read["./traces/0f/trace_full_~2f1a0f.json"])["icao"] == "~2f1a0f"


def test_a_file_that_is_not_a_trace_is_refused():
    with pytest.raises(ValueError):
        decode_trace(b'{"aircraft": []}')
    with pytest.raises(ValueError):
        decode_trace(b"[1, 2]")


def test_the_region_is_a_great_circle_radius():
    def north_of_centre(distance_m):
        return PARIS.latitude_deg + math.degrees(distance_m / EARTH_RADIUS_M)

    lat = np.array([north_of_centre(199_900.0), north_of_centre(200_100.0), PARIS.latitude_deg])
    lon = np.array([PARIS.longitude_deg, PARIS.longitude_deg, PARIS.longitude_deg + 2.0])
    # 2 degrees of longitude at 48.86 N are about 146 km
    assert PARIS.contains(lat, lon).tolist() == [True, False, True]


def test_a_trace_is_cut_at_stale_points_and_new_legs_and_keeps_ads_b_only():
    aircraft = {"flight": "AFR123  ", "category": "A3"}
    points = [
        point(0.0, aircraft=aircraft),
        point(10.0),
        point(20.0, source="mlat"),         # dropped: not the aircraft's own ADS-B position
        point(30.0),
        point(60.0, flags=1),               # stale: begins piece 1
        point(70.0, alt="ground", gs=10.0),
        point(80.0, flags=2 | 4),           # new leg: begins piece 2
        point(90.0, lat=None, lon=None),    # no position
        point(100.0),
        point(110.0, flags=1),              # piece 3 keeps one point only: dropped
    ]
    counts = Counter()
    flights = flights_of_trace(trace(points), DAY, PARIS, ["adsb_icao"], counts)
    assert [f.flight_id for f in flights] == [f"3c6444_{DAY}_0", f"3c6444_{DAY}_1", f"3c6444_{DAY}_2"]
    first, second, third = flights
    np.testing.assert_allclose(first.time_s - DAY_START_S - 3600.0, [0.0, 10.0, 30.0])
    np.testing.assert_allclose(second.time_s - DAY_START_S - 3600.0, [60.0, 70.0])
    np.testing.assert_allclose(third.time_s - DAY_START_S - 3600.0, [80.0, 100.0])
    assert first.callsign == "AFR123" and second.callsign == ""
    assert first.source == SOURCE and first.icao24 == "3c6444"
    np.testing.assert_allclose(first.groundspeed_mps, 400.0 * KNOT_MPS)
    assert second.onground.tolist() == [False, True]
    assert math.isnan(second.altitude_ft[1]) and second.altitude_ft[0] == 30000.0
    assert counts["traces"] == 1 and counts["traces_kept"] == 1 and counts["pieces_kept"] == 3
    assert counts["points"] == 10 and counts["points_kept"] == 8
    assert counts["source_adsb_icao"] == 8 and counts["source_mlat"] == 1


def test_points_outside_the_day_or_the_region_are_dropped():
    points = [
        point(-20.0),                        # the day before
        point(-10.0),
        point(0.0),
        point(10.0, lat=51.5, lon=-0.1),     # London
        point(20.0),
        point(86_400.0 - 10.0),              # the next day
    ]
    counts = Counter()
    flights = flights_of_trace(trace(points, start=DAY_START_S + 10.0), DAY, PARIS, ["adsb_icao"], counts)
    assert len(flights) == 1
    np.testing.assert_allclose(flights[0].time_s - DAY_START_S, [0.0, 10.0, 30.0])
    assert counts["points_outside_day"] == 2 and counts["points_outside_region"] == 1


def test_a_trace_with_no_point_kept_gives_no_flight():
    counts = Counter()
    assert flights_of_trace(trace([point(0.0, source="mlat"), point(10.0, source="mlat")]),
                            DAY, PARIS, ["adsb_icao"], counts) == []
    assert counts["traces"] == 1 and counts["traces_kept"] == 0


def _flight(flight_id, start_s, east_mps=200.0):
    time = start_s + np.arange(0.0, 700.0, 2.0)
    lat0, lon0 = 48.8, 2.3
    lon = lon0 + np.degrees(east_mps * (time - start_s) / (EARTH_RADIUS_M * math.cos(math.radians(lat0))))
    lat = lat0 + 0.0 * time
    n = len(time)
    return FlightPoints(flight_id, SOURCE, flight_id[:6], "", time, lat, lon, np.full(n, 30000.0),
                        np.full(n, east_mps), np.full(n, 90.0), np.zeros(n, dtype=bool))


def test_the_sets_can_come_from_several_raw_files(tmp_path):
    (tmp_path / "evaluation.yaml").write_text("burn_in_s: 20.0\n")
    pipeline = load_yaml(ROOT / "configs/realdata_adsblol.yaml")["pipeline"]
    one = RawFlights.from_flights([_flight("aaaaaa_0", DAY_START_S + 100.0)])
    two = RawFlights.from_flights([_flight("bbbbbb_0", DAY_START_S + 5000.0),
                                   _flight("cccccc_0", DAY_START_S + 9000.0)])
    save_raw_flights(one, tmp_path / "one.npz")
    save_raw_flights(two, tmp_path / "two.npz")
    base = {"evaluation": "evaluation.yaml", "pipeline": pipeline}
    single = RealData.load({**base, "raw": {"traffic_samples": "one.npz"}}, tmp_path)
    second = RealData.load({**base, "raw": {"files": ["two.npz"]}}, tmp_path)
    both = RealData.load({**base, "raw": {"files": ["one.npz", "two.npz"]}}, tmp_path)
    assert single.raw_sha256 == sha256_of_file(tmp_path / "one.npz")  # as in Phase 6
    assert both.raw_sha256 != single.raw_sha256
    assert [p.name for p in both.raw_files] == ["one.npz", "two.npz"]
    assert single.segments and second.segments
    assert [s.flight_id for s in both.segments] == (
        [s.flight_id for s in single.segments] + [s.flight_id for s in second.segments]
    )
    assert both.counts == single.counts + second.counts
    assert both.counts["flights"] == 3


def test_the_addendum_config_changes_only_the_gap_rule_of_phase_6():
    phase6 = load_yaml(ROOT / "configs/realdata.yaml")
    addendum = load_yaml(ROOT / "configs/realdata_adsblol.yaml")
    assert addendum["pipeline"] == {**phase6["pipeline"], "max_gap_s": 35.0}
    assert addendum["radar"] == phase6["radar"]
    parts = addendum["parts"]
    assert parts == {"train": ["2026-11-18", "2026-11-25"], "validation": ["2026-12-02"],
                     "test": ["2026-12-09"]}
    assert sorted(addendum["adsblol"]["days"]) == sorted(day for days in parts.values() for day in days)
    assert [f"data/real/raw/adsblol/paris_{day}.npz" for day in addendum["adsblol"]["days"]] == (
        addendum["raw"]["files"]
    )
    seeds = [entry["seed"] for entry in addendum["sets"].values()]
    assert len(set(seeds)) == 3
    assert not set(seeds) & {entry["seed"] for entry in phase6["sets"].values()}
    assert addendum["version"] != phase6["version"]


def test_the_gaps_between_kept_points_are_counted_by_day(tmp_path):
    (tmp_path / "evaluation.yaml").write_text("burn_in_s: 20.0\n")
    pipeline = load_yaml(ROOT / "configs/realdata_adsblol.yaml")["pipeline"]
    flight = _flight("aaaaaa_0", DAY_START_S + 100.0)
    save_raw_flights(RawFlights.from_flights([flight]), tmp_path / "one.npz")
    data = RealData.load(
        {"evaluation": "evaluation.yaml", "pipeline": pipeline, "raw": {"files": ["one.npz"]}},
        tmp_path,
    )
    assert list(data.gaps) == [DAY]
    np.testing.assert_allclose(data.gaps[DAY], np.diff(flight.time_s))
    summary = gap_summary([2.0, 10.0, 31.0, 40.0])
    assert summary["gaps"] == 4 and summary["max_s"] == 40.0
    assert summary["share_over_5_s"] == 0.75 and summary["share_over_30_s"] == 0.5
    assert summary["share_over_35_s"] == 0.25 and summary["share_over_60_s"] == 0.0
    assert gap_summary([]) == {"gaps": 0}
