# FDLAS — Flight Dynamics & Landing Analysis System

**FDLAS is the first aviation-domain engineering module in a broader development-simulator initiative.**

Initial development is **FlightGear-first**. We will use FlightGear as the aircraft simulation runtime, build a read-only telemetry and experiment workflow, and develop repeatable flight-dynamics and landing-analysis capabilities before investing in physical recorder hardware.

The longer-term direction is the **SimGear Development Environment (SGDE)**: a reusable simulator and engineering workbench for modeling, integrating, testing, and analyzing inventions across aviation and other domains. FDLAS is the first proving ground—not the entire platform.

> **Naming note:** FlightGear already includes an upstream software library named SimGear. SGDE is a working label for our broader development environment, not that library or an official FlightGear component. Choose a distinct public name before release.

> **Project status:** early architecture and software foundation. No flight-test validation, aircraft approval, or certified function is claimed.

## Project boundaries

| Project | Responsibility |
|---|---|
| **SGDE (future platform)** | Shared project/workspace model, scenario and experiment orchestration, common telemetry/replay/validation/reporting services, model/plugin interfaces |
| **FDLAS software (this repository)** | FlightGear adapter, aviation telemetry semantics, takeoff/landing analysis, replay and reports |
| **FDLAS hardware (optional)** | Physical sensors, embedded acquisition, PCB, firmware, power, storage, enclosure, calibration and bench validation |

The first development milestones require **no hardware purchase**. FlightGear is the initial data source. Hardware is a later optional path for comparing simulation data with physical measurements.

## Start here

- [SGDE platform vision](docs/platform-vision.md)
- [FDLAS software architecture](docs/architecture.md)
- [FDLAS roadmap](docs/roadmap.md)
- [Telemetry contract](docs/telemetry-contract.md)
- [Telemetry JSON Schema](schemas/telemetry-v0.1.schema.json)
- [FDLAS hardware project](https://github.com/CosmicIndustries/FDLAS-Hardware)

## FlightGear-first development

1. Pin the FlightGear build and target PA28 configuration.
2. Inspect actual Property Tree values, units, update rates, and simulation-time semantics.
3. Build a read-only telemetry adapter.
4. Capture canonical JSONL data with scenario and run metadata.
5. Replay and visualize deterministic scenarios.
6. Implement and regression-test takeoff, touchdown, bounce, and rollout analysis.
7. Extract reusable experiment tooling only after the first vertical slice works.

The adapter must preserve source values and distinguish simulated state from physical sensor measurements.

## Validation status

The draft v0.1 telemetry schema has structural tests for representative valid records, required fields, coordinate-frame declarations, vector dimensions, timestamp bounds, geographic bounds, and malformed records. Run locally with:

```bash
python -m pip install -e ".[dev]"
python -m pytest -q
```

GitHub Actions runs the suite on pushes and pull requests to `main`. These tests validate schema structure only; they do not validate FlightGear field mappings, physical sensor behavior, timing accuracy, coordinate transformations, or event algorithms.

## Safety and intended use

FlightGear output is simulated data, not a measurement of a real aircraft. Physical sensor data has separate calibration, mounting, synchronization, and uncertainty limitations. Do not use experimental FDLAS outputs as the sole basis for airworthiness, maintenance release, pilot qualification, or operational go/no-go decisions. Any actual-aircraft installation requires appropriate owner/operator authorization and qualified maintenance review.

## Origin and attribution

This repository began as a fork of [JA3297/Open-FOQA](https://github.com/JA3297/Open-FOQA). The upstream tree contains only repository metadata, a license, and a README; it provides no reusable source modules, firmware, hardware design, sample datasets, or executable analysis pipeline. Its proposed logging and FOQA features are aspirations, not demonstrated implementation. Upstream history and the existing license file are retained.
