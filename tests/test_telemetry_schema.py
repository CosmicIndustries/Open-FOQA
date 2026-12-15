"""Structural contract tests for the draft FDLAS telemetry schema.

These tests validate JSON shape and declared constraints. They do not validate
sensor physics, timestamp accuracy, frame transformations, or flight-event logic.
"""
import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator, FormatChecker

SCHEMA_PATH = (
    Path(__file__).resolve().parents[1]
    / "schemas"
    / "telemetry-v0.1.schema.json"
)


@pytest.fixture(scope="module")
def schema():
    document = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(document)
    return document


@pytest.fixture(scope="module")
def validator(schema):
    return Draft202012Validator(schema, format_checker=FormatChecker())


def valid_record():
    return {
        "schema_version": "0.1",
        "timestamp_ns": 1_800_000_000_000_000_000,
        "source": {"type": "flightgear", "id": "test-session"},
        "flight_state": {
            "on_ground": True,
            "latitude_deg": 31.2,
            "longitude_deg": -81.5,
            "ground_speed_mps": 0.0,
        },
        "imu": {
            "frame": "body_frd",
            "accelerometer": {"specific_force_mps2": [0.0, 0.0, -9.80665]},
            "gyroscope": {"angular_rate_rad_s": [0.0, 0.0, 0.0]},
        },
        "quality": {"valid": True, "flags": [], "sample_interval_ns": 10_000_000},
    }


def test_schema_is_valid_draft_2020_12(schema):
    Draft202012Validator.check_schema(schema)


def test_minimal_record_is_valid(validator):
    assert validator.is_valid({
        "schema_version": "0.1",
        "timestamp_ns": 1,
        "source": {"type": "other", "id": "fixture"},
    })


def test_full_representative_record_is_valid(validator):
    assert validator.is_valid(valid_record())


@pytest.mark.parametrize(
    "mutation",
    [
        lambda r: r.pop("schema_version"),
        lambda r: r.pop("timestamp_ns"),
        lambda r: r.pop("source"),
        lambda r: r.update(schema_version="9.0"),
        lambda r: r.update(timestamp_ns=-1),
        lambda r: r.update(unrecognized_root_field=True),
        lambda r: r["source"].update(type="unknown_source"),
        lambda r: r["flight_state"].update(latitude_deg=91.0),
        lambda r: r["flight_state"].update(longitude_deg=-181.0),
        lambda r: r["imu"].update(frame="ned"),
        lambda r: r["imu"]["accelerometer"].update(
            specific_force_mps2=[0.0, 1.0]
        ),
        lambda r: r["quality"].update(sample_interval_ns=0),
    ],
)
def test_invalid_records_are_rejected(validator, mutation):
    record = valid_record()
    mutation(record)
    assert not validator.is_valid(record)


def test_null_is_not_used_for_required_timestamp(validator):
    record = valid_record()
    record["timestamp_ns"] = None
    assert not validator.is_valid(record)


def test_time_provenance_record_is_valid(validator):
    record = valid_record()
    record["time"] = {
        "clock_id": "fg-run-001",
        "clock_source": "flightgear_simulation",
        "timescale": "SIMULATION",
        "source_timestamp_ns": 12_500_000_000,
        "simulation_time_s": 12.5,
        "mission_elapsed_s": 12.5,
        "synchronization_state": "not_applicable",
        "mapping_method": "simulator-run-clock",
    }
    assert validator.is_valid(record)


def test_invalid_time_provenance_is_rejected(validator):
    record = valid_record()
    record["time"] = {
        "clock_source": "sunny_clock",
        "timescale": "SIMULATION",
        "uncertainty_ns": -1,
    }
    assert not validator.is_valid(record)


def test_utc_timestamp_remains_distinct_from_simulation_time(validator):
    record = valid_record()
    record["time"] = {
        "clock_source": "flightgear_simulation",
        "timescale": "SIMULATION",
        "simulation_time_s": 42.0,
        "synchronization_state": "not_applicable",
    }
    assert validator.is_valid(record)
    assert record["timestamp_ns"] == 1_800_000_000_000_000_000


def test_unknown_optional_nested_metadata_is_tolerated(validator):
    record = valid_record()
    record["source"]["adapter_build"] = "test-build"
    record["aircraft"] = {"model": "PA-28-161"}
    assert validator.is_valid(record)
