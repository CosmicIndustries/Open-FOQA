"""Event analysis on recordings made by the FlightGear adapter (the mga-fdlas add-on in
CosmicIndustries/fgfs-mga), in FlightGear 2020.3.18 with the JSBSim c172p at PHNL, flown by
that repo's test driver. Software rendering ran at about 7 frames a second, so these are ~7 Hz.

The expected values are what the add-on's live monitor reported during the same flights
(peak g, sink rate, bounces), which checks the two implementations against each other. They
are not checks against a real aircraft.
"""
import json
import math
from pathlib import Path

import pytest

from fdlas.events import detect
from fdlas.telemetry import G0, channels_from_records, load_jsonl, split_at_clock_steps, validate_records

FIX = Path(__file__).resolve().parent / "fixtures"


def events(name):
    ch = channels_from_records(load_jsonl(FIX / name, root=FIX))
    out = []
    for part in split_at_clock_steps(ch):
        out.extend(detect(part))
    return ch, out


def one(evs, kind):
    found = [e for e in evs if e["type"] == kind]
    assert len(found) == 1, [e["type"] for e in evs]
    return found[0]


def v(ev, k):
    return ev["metrics"][k]["value"]


@pytest.mark.parametrize("name", ["fg2020.3-c172p-circuit-bounced.jsonl.gz",
                                  "fg2020.3-c172p-circuit-nose-first.jsonl.gz"])
def test_recordings_follow_the_schema(name):
    pytest.importorskip("jsonschema")
    assert validate_records(load_jsonl(FIX / name, root=FIX)) == []


def test_flightgear_accelerations_are_frd_specific_force():
    ch, _ = events("fg2020.3-c172p-circuit-bounced.jsonl.gz")
    # first samples: parked, nose slightly up; gravity resolved into body axes
    sf, att = ch.sf[0], ch.att[0]
    pitch = att[1]
    assert sf[0] == pytest.approx(G0 * math.sin(pitch), abs=0.05)
    assert sf[2] == pytest.approx(-G0 * math.cos(pitch), abs=0.1)


def test_bounced_landing_matches_live_monitor():
    ch, ev = events("fg2020.3-c172p-circuit-bounced.jsonl.gz")
    assert ch.source_type == "flightgear" and ch.time_basis == "simulation"
    to = one(ev, "takeoff")
    assert v(to, "liftoff_ias_mps") / 0.514444 == pytest.approx(58, abs=1.5)
    assert v(to, "roll_distance_m") / 0.3048 == pytest.approx(890, rel=0.03)   # live monitor: 890 ft
    ld = one(ev, "landing")
    live = json.loads((FIX / "fg2020.3-c172p-circuit-bounced.live.json").read_text())
    assert v(ld, "peak_nz_g") == pytest.approx(live["peak_nz_g"], abs=0.02)
    assert v(ld, "bounce_count") == live["bounces"]
    assert v(ld, "sink_rate_mps") * 196.850394 == pytest.approx(live["sink_rate_fpm"], abs=30)
    assert "simulated_data" in ld["flags"] and "low_sample_rate_peaks_may_be_missed" in ld["flags"]


def test_nose_wheel_first_touchdown_is_caught():
    _, ev = events("fg2020.3-c172p-circuit-nose-first.jsonl.gz")
    ld = one(ev, "landing")
    assert "nose_first" in ld["flags"]
    assert v(ld, "peak_nz_g") == pytest.approx(1.98, abs=0.02)
    assert v(ld, "main_gear_delay_s") == pytest.approx(1.6, abs=0.1)     # wheelbarrowed before the mains
    assert v(ld, "sink_rate_mps") > 0


def test_startup_frames_are_reported_as_gaps():
    ch, ev = events("fg2020.3-c172p-circuit-bounced.jsonl.gz")
    assert any(i["type"] == "gap" for i in ch.issues)
    assert any(e["type"] == "data_quality" for e in ev)
