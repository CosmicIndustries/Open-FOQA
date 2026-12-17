"""Event-detector regression tests against synthetic circuits whose truth is known.

These check the detector logic and the telemetry plumbing. They do not show that any
FlightGear property or physical sensor means what the mapping says; see
tests/test_flightgear_fixture.py for a recording made by the FlightGear add-on.
"""
import json

import pytest

from fdlas.__main__ import main
from fdlas.compare import rank
from fdlas.events import DetectorConfig, detect, runs
from fdlas.synthetic import Scenario, generate
from fdlas.telemetry import (TelemetryError, channels_from_records, check_timing, load_jsonl,
                             split_at_clock_steps, validate_records)


def run(**kw):
    sc = Scenario(**kw)
    recs = generate(sc)
    return sc, recs, detect(channels_from_records(recs))


def of(events, kind):
    return [e for e in events if e["type"] == kind]


def val(ev, key):
    return ev["metrics"][key]["value"]


def test_synthetic_records_follow_the_schema():
    pytest.importorskip("jsonschema")
    _, recs, _ = run(bounce=True, nose_first=True)
    assert validate_records(recs) == []


def test_normal_circuit_events_in_order():
    sc, _, ev = run()
    kinds = [e["type"] for e in ev]
    assert kinds == ["taxi", "takeoff", "landing", "taxi"]
    to, ld = of(ev, "takeoff")[0], of(ev, "landing")[0]
    assert to["t_end"] == pytest.approx(sc.truth["liftoff_t"][0], abs=0.03)
    assert to["t_start"] == pytest.approx(sc.truth["roll_start_t"][0], abs=0.1)
    assert val(to, "roll_distance_m") == pytest.approx(sc.truth["roll_distance_m"][0], rel=0.01)
    assert val(to, "rotation_method") == "nose_gear_unloaded"
    assert val(to, "rotation_ias_mps") == pytest.approx(sc.rotate_mps, abs=0.1)
    assert ld["t_start"] == pytest.approx(sc.truth["touchdown_t"][0], abs=0.03)
    assert val(ld, "peak_nz_g") == pytest.approx(sc.touchdown_peak_g, abs=0.02)
    assert val(ld, "sink_rate_last_sample_mps") == pytest.approx(sc.sink_at_touchdown_mps, abs=0.05)
    assert val(ld, "bounce_count") == 0
    assert "nose_first" not in ld["flags"]
    assert val(ld, "nose_gear_delay_s") == pytest.approx(1.6, abs=0.1)
    expected_rollout = (sc.touchdown_mps ** 2 - (10 * 0.514444) ** 2) / (2 * sc.rollout_decel_mps2)
    assert val(ld, "rollout_distance_m") == pytest.approx(expected_rollout, rel=0.03)
    assert to["confidence"] == ld["confidence"] == "high"


def test_bounce_is_counted():
    _, _, ev = run(bounce=True)
    ld = of(ev, "landing")[0]
    assert val(ld, "bounce_count") == 1
    assert "bounced" in ld["flags"]
    b = val(ld, "bounces")[0]
    assert b["airborne_s"] == pytest.approx(1.0, abs=0.1)
    assert b["recontact_peak_nz_g"] > 1.1
    assert len(of(ev, "takeoff")) == 1          # the bounce is not a new flight


def test_nose_first_touchdown_is_flagged():
    _, _, ev = run(nose_first=True)
    ld = of(ev, "landing")[0]
    assert "nose_first" in ld["flags"]
    assert val(ld, "nose_gear_delay_s") < 0


def test_touch_and_go_splits_rollout_and_next_takeoff():
    sc, _, ev = run(touch_and_go=True)
    to = of(ev, "takeoff")
    ld = of(ev, "landing")
    assert len(to) == 2 and len(ld) == 2
    assert "touch_and_go" in to[1]["flags"] and "touch_and_go" not in to[0]["flags"]
    assert "followed_by_takeoff" in ld[0]["flags"]
    assert ld[0]["t_end"] <= to[1]["t_start"] + 1e-9
    assert val(to[1], "roll_distance_m") == pytest.approx(sc.truth["roll_distance_m"][1], rel=0.02)


def test_firmer_landing_ranks_rougher_against_history():
    _, _, soft = run(touchdown_peak_g=1.15, seed=2)
    _, _, mid = run(touchdown_peak_g=1.3, seed=3)
    _, _, firm = run(touchdown_peak_g=1.6, seed=4)
    history = of(soft, "landing") + of(mid, "landing")
    r = rank(of(firm, "landing")[0], history)
    assert r["peak_nz_g"]["rougher_than"] == 2
    assert r["peak_nz_g"]["compared_with"] == 2
    r2 = rank(of(soft, "landing")[0], of(mid, "landing") + of(firm, "landing"))
    assert r2["peak_nz_g"]["rougher_than"] == 0


def test_rough_taxi_scores_rougher():
    _, _, smooth = run(taxi_rough_g=0.01)
    _, _, rough = run(taxi_rough_g=0.08)
    s = val(of(smooth, "taxi")[0], "vertical_std_g")
    r = val(of(rough, "taxi")[0], "vertical_std_g")
    assert s == pytest.approx(0.01, rel=0.2)
    assert r == pytest.approx(0.08, rel=0.2)


def test_no_absolute_severity_verdicts():
    """Guard the project rule: no built-in hard-landing threshold or verdict."""
    _, _, ev = run(touchdown_peak_g=2.5)
    text = json.dumps(ev).lower()
    assert "hard" not in text
    assert all("hard" not in k for k in DetectorConfig().as_dict())


def test_missing_contact_data_is_reported_not_guessed():
    _, recs, _ = run()
    for r in recs:
        r["flight_state"].pop("gear")
        r["flight_state"].pop("on_ground")
    ev = detect(channels_from_records(recs))
    assert [e["type"] for e in ev] == ["data_quality"]
    assert "no_ground_contact_data" in ev[0]["flags"]


def test_on_ground_flag_alone_still_finds_events():
    _, recs, _ = run()
    for r in recs:
        r["flight_state"].pop("gear")
    ev = detect(channels_from_records(recs))
    assert len(of(ev, "takeoff")) == 1 and len(of(ev, "landing")) == 1
    assert val(of(ev, "takeoff")[0], "rotation_method") == "pitch_rise"


def test_clock_reset_splits_the_run():
    _, a, _ = run(seed=5)
    _, b, _ = run(seed=6)
    ch = channels_from_records(a + b)          # second run restarts simulation time at 0
    assert any(i["type"] == "clock_step_back" for i in ch.issues)
    parts = split_at_clock_steps(ch)
    assert len(parts) == 2
    assert sum(len(of(detect(p), "landing")) for p in parts) == 2


def test_gap_detection():
    t = [i * 0.02 for i in range(100)] + [5.0 + i * 0.02 for i in range(50)]
    assert [i["type"] for i in check_timing(t)] == ["gap"]


def test_runs_inherit_unknown_state():
    assert runs([True, None, False, False, None, True]) == [(True, 0, 2), (False, 2, 5), (True, 5, 6)]


def test_mixed_time_bases_rejected():
    _, recs, _ = run()
    recs[10] = dict(recs[10])
    recs[10].pop("time")
    with pytest.raises(TelemetryError):
        channels_from_records(recs)


def test_cli_writes_report_and_json(tmp_path, capsys, monkeypatch):
    monkeypatch.setenv("FDLAS_DATA_DIR", str(tmp_path))
    hist = tmp_path / "hist"
    hist.mkdir()
    for seed, peak in ((7, 1.2), (8, 1.25)):
        (hist / f"r{seed}.jsonl").write_text("\n".join(json.dumps(r) for r in generate(Scenario(seed=seed, touchdown_peak_g=peak))))
    runf = hist / "now.jsonl"
    runf.write_text("\n".join(json.dumps(r) for r in generate(Scenario(seed=9, touchdown_peak_g=1.5))) + "\n{\"cut")
    out = tmp_path / "out.json"
    assert main(["analyze", str(runf), "--history", str(hist), "--json", str(out)]) == 0
    text = capsys.readouterr().out
    assert "LANDING" in text and "TAKEOFF" in text and "rougher than 2 of 2" in text
    data = json.loads(out.read_text())
    landing = [e for e in data["events"] if e["type"] == "landing"][0]
    assert landing["compared_with_history"]["peak_nz_g"]["rougher_than"] == 2
    assert len(load_jsonl(runf, root=tmp_path)) == len(generate(Scenario(seed=9)))   # truncated last line skipped
