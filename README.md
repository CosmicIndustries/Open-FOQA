# FDLAS — Flight Dynamics & Landing Analysis System

**FDLAS is an open software platform for acquiring, replaying, and analyzing flight-dynamics telemetry from flight simulators and experimental aircraft instrumentation.**

This repository is the software side of FDLAS. The physical recorder, sensor electronics, PCB, enclosure, and embedded hardware firmware belong in a separate hardware repository.

> **Project status:** early architecture and software foundation. No flight-test validation, aircraft approval, or certified function is claimed.

## Project goals

- Capture high-resolution flight-dynamics telemetry.
- Analyze takeoff, landing, taxi, and ground-roll events.
- Support FlightGear as the first acquisition source.
- Accept telemetry from independent hardware recorders through versioned adapters.
- Preserve raw measurements alongside derived and filtered values.
- Provide reproducible event detection, replay, plots, and export.
- Keep simulator and hardware data comparable through one canonical telemetry contract.

## Repository boundaries

| Repository | Responsibility |
|---|---|
| **FDLAS software** (this repository) | Adapters, telemetry contract, ingestion, event detection, analysis, replay, visualization, reporting, tests |
| **FDLAS hardware** (separate repository) | Sensor selection, electronics, PCB, firmware, power, storage, enclosure, mounting, calibration procedures, bench validation |

Hardware acquires, timestamps, calibrates, validates, and stores or transmits measurements. Flight-event interpretation and analysis belong in this software repository.

## Acquisition sources

### FlightGear
The initial adapter will read FlightGear's Property Tree and emit canonical FDLAS telemetry. It must preserve source values and clearly distinguish simulated state from physical sensor measurements.

### External recorder
A hardware adapter will ingest recorded or streamed telemetry from the separate FDLAS hardware project. The transport may evolve; the canonical schema is the stable boundary.

## Initial analysis scope

1. Takeoff roll, acceleration profile, rotation, and liftoff.
2. Touchdown event, vertical response, and post-contact settling.
3. Bounce and pitch-oscillation detection.
4. Rollout deceleration and directional stability indicators.
5. Taxi vibration and ground handling.
6. Data quality, sensor saturation, timing gaps, and calibration status.

Severity labels and operational thresholds must be aircraft- and context-specific, evidence-based, and validated. FDLAS is not an approved substitute for aircraft maintenance inspection, certified structural-load measurement, or an approved flight data monitoring system.

## Coordinate and measurement conventions

The canonical body frame is **FRD**: X forward, Y right, Z down.

Raw accelerometer output is specific force, not automatically gravity-compensated linear acceleration. Gyroscopes report angular rate, not attitude. Attitude and earth-frame quantities are derived products and must identify their estimator, frame, and validity.

Units are SI by default unless a field explicitly declares otherwise. Timestamps are UTC Unix epoch nanoseconds where available; adapters must document clock source and synchronization quality.

## Validation status

The draft v0.1 telemetry schema has structural tests covering valid records, required fields, coordinate-frame declarations, vector dimensions, timestamp bounds, geographic bounds, and rejection of malformed records. Run locally with:

```bash
python -m pip install -e ".[dev]"
python -m pytest -q
```

GitHub Actions is configured to run the test suite on pushes and pull requests to `main`. A green CI run is required before treating the test suite as continuously verified. These tests validate schema structure only; they do not validate physical sensor behavior, timing accuracy, coordinate transformations, or flight-event algorithms.

## Repository map

```text
.
├── .github/workflows/tests.yml
├── docs/
│   ├── architecture.md
│   ├── telemetry-contract.md
│   └── roadmap.md
├── schemas/
│   └── telemetry-v0.1.schema.json
├── src/fdlas/
├── tests/
│   └── test_telemetry_schema.py
└── pyproject.toml
```

## Safety and intended use

FDLAS is an experimental engineering and training-analysis project. Data quality depends on sensor selection, installation, calibration, synchronization, mounting, and validation. Measurements from a cockpit-mounted sensor are not automatically equivalent to aircraft center-of-gravity loads. Do not use experimental FDLAS outputs as the sole basis for airworthiness, maintenance release, pilot qualification, or operational go/no-go decisions.

Any installation or connection to an actual aircraft must be reviewed and approved through the aircraft owner/operator and appropriately authorized maintenance personnel. Initial development should use FlightGear and independent bench testing.

## Origin and attribution

This repository began as a fork of [JA3297/Open-FOQA](https://github.com/JA3297/Open-FOQA). The upstream repository's initial contents were a project concept/placeholder rather than a functioning acquisition and analysis implementation. FDLAS is being developed as a distinct software project; upstream history and the existing license file are retained.

## Upstream Open-FOQA audit

The upstream repository was inspected before retaining or replacing content. Its tracked tree contains only `.gitattributes`, `.gitignore`, `LICENSE`, and `README.md`; the complete visible history contains two commits (initial commit and a README update). There are no source modules, hardware design files, firmware, sample datasets, or executable analysis pipeline to reuse.

Useful inherited material is therefore limited to the original project concept and its proposed division between acquisition hardware and analysis software. The README's claims about high-rate logging, CSV/JSON export, wireless upload, and FOQA analysis are aspirations, not demonstrated implementation in that repository.

The CC0 file is retained with the fork. It does not automatically grant rights to third-party trademarks, patents, or materials that may be referenced in future work.

Upstream: https://github.com/JA3297/Open-FOQA
