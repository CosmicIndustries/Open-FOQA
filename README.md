

# FDLAS — Flight Dynamics and Loads Analysis System

**FDLAS is the project.** FlightGear, with its SimGear libraries, is the initial development and simulation environment we use to build and test FDLAS. It is a toolchain/runtime choice—not a change in FDLAS's identity or scope.

The immediate objective is to develop and validate FDLAS flight-data acquisition, telemetry handling, flight-event detection, replay, and takeoff/landing analysis using repeatable FlightGear scenarios. Physical recorder hardware is a separate, optional path and is not required for the current software work.
<br>
<img width="1536" height="1024" alt="FDLAS Flight Dynamics and Loads Analysis" src="https://github.com/user-attachments/assets/254b285c-518b-4a06-970f-5e5c517261aa" />

> **Project status:** early architecture and software foundation. No flight-test validation, aircraft approval, or certified function is claimed.

## Project boundaries

| Component | Responsibility |
|---|---|
| **FDLAS software (this repository)** | FlightGear data adapter, aviation telemetry semantics, data validation, event detection, replay, visualization, analysis, and reports |
| **FDLAS hardware (separate, optional repository)** | Physical sensors, embedded acquisition, PCB, firmware, power, storage, enclosure, calibration, and bench validation |

FlightGear/SimGear provide the development and simulation environment for the initial implementation. FDLAS remains the system being developed. No separate general-purpose simulator platform is part of the current FDLAS scope.

## Start here

- [FDLAS software architecture](docs/architecture.md)
- [FDLAS roadmap](docs/roadmap.md)
- [Telemetry contract](docs/telemetry-contract.md)
- [Telemetry JSON Schema](schemas/telemetry-v0.1.schema.json)
- [Timekeeping and clock provenance](docs/timekeeping.md)
- [Event analysis](docs/event-analysis.md)
- [FlightGear adapter](docs/flightgear-adapter.md)
- [FDLAS hardware project](https://github.com/CosmicIndustries/FDLAS-Hardware)

## FlightGear development workflow

1. Pin the FlightGear build and target PA28 configuration used for development.
2. Inspect actual Property Tree values, units, update rates, and simulation-time semantics.
3. Build a read-only telemetry adapter.
4. Capture canonical JSONL data with scenario and run metadata.
5. Replay and visualize deterministic scenarios.
6. Implement and regression-test takeoff, touchdown, bounce, and rollout analysis.
7. Keep simulator-originated values explicitly labeled as simulated data.

The adapter must preserve source values and distinguish simulated state from physical sensor measurements.

## Event analysis

`fdlas` finds takeoffs (roll, rotation, lift-off), landings (touchdown, bounces, settling,
rollout) and taxi stretches in a recording, and compares each with your own earlier ones. It
applies no hard-landing threshold. See [event-analysis.md](docs/event-analysis.md).

```bash
python -m fdlas validate run.jsonl
python -m fdlas analyze run.jsonl --history . --json report.json
```

It reads runs only from one folder, the FDLAS data folder: `$FDLAS_DATA_DIR` if set, otherwise
the add-on's export folder `$FG_HOME/Export/fdlas` (`~/.fgfs/Export/fdlas`). A bare file name is
looked up there, and a path outside it is refused.

The FlightGear recorder that writes these files is the `mga-fdlas` add-on in
[fgfs-mga](https://github.com/CosmicIndustries/fgfs-mga); see
[flightgear-adapter.md](docs/flightgear-adapter.md) for its property map and what has been
checked.

## Validation status

The draft v0.1 telemetry schema has structural tests for representative valid records, required fields, coordinate-frame declarations, vector dimensions, timestamp bounds, geographic bounds, and malformed records. Run locally with:

```bash
python -m pip install -e ".[dev]"
python -m pytest -q
```

GitHub Actions runs the suite on pushes and pull requests to `main`. The schema tests validate structure only. The event tests check the detectors against synthetic circuits with known truth and against one recorded FlightGear 2020.3 circuit. None of it validates physical sensor behavior, timing accuracy against a reference, or agreement with a real aircraft.

## Safety and intended use

FlightGear output is simulated data, not a measurement of a real aircraft. Physical sensor data has separate calibration, mounting, synchronization, and uncertainty limitations. Do not use experimental FDLAS outputs as the sole basis for airworthiness, maintenance release, pilot qualification, or operational go/no-go decisions. Any actual-aircraft installation requires appropriate owner/operator authorization and qualified maintenance review.

## Origin and attribution

This repository began as a fork of [JA3297/Open-FOQA](https://github.com/JA3297/Open-FOQA). The upstream tree contains only repository metadata, a license, and a README; it provides no reusable source modules, firmware, hardware design, sample datasets, or executable analysis pipeline. Its proposed logging and FOQA features are aspirations, not demonstrated implementation. Upstream history and the existing license file are retained.


<img width="1536" height="1024" alt="FDLAS Flight Dynamics and Ground Cycle Analysis" src="https://github.com/user-attachments/assets/ead4c7b4-2da2-479f-990b-8d3fcc0e2781" />
