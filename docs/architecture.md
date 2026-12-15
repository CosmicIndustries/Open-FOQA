# FDLAS Software Architecture

## 1. Role in the wider development simulator

FDLAS is the first aviation-domain module in the broader **SimGear Development Environment (SGDE)** direction: a reusable development simulator intended to support engineering experiments across multiple invention domains.

The initial implementation is FlightGear-first. FlightGear provides the aircraft simulation runtime; FDLAS adds read-only telemetry acquisition, validation, replay, and flight-event analysis. The wider platform should be extracted incrementally from working capabilities rather than built as a speculative framework.

See [SGDE Platform Vision](platform-vision.md). Naming note: FlightGear already has an upstream library named SimGear; SGDE is a working label for the broader development environment, not that library or an official FlightGear component.

## 2. Design principle

Separate acquisition from interpretation. Each source adapter translates its source into the same versioned telemetry contract. The analysis pipeline consumes canonical records and must not depend on whether the source was FlightGear or a physical recorder.

```text
FlightGear Property Tree ──> FlightGear adapter ──┐
                                                  ├─> Canonical telemetry
FDLAS hardware recorder ───> Device adapter ─────┘
       (separate repository)                         |
                                                    v
                                      Validation / normalization
                                                    |
                                                    v
                                       Event detection + analysis
                                +-------------------+----------------+
                                v                   v                v
                              Replay              Reports           Export
```

## 3. Components

### Source adapters
- Read or receive source data.
- Preserve source timestamps and source identifiers.
- Map source axes, units, and status flags.
- Report missing, stale, invalid, or saturated measurements.
- Emit canonical records without silently inventing values.

Initial adapters:
- `flightgear`: FlightGear Property Tree / Nasal bridge; first implementation priority.
- `fdlas_device`: recorder file or stream ingestion; future and not required for initial FlightGear work.

### Telemetry contract

The contract defines coordinate frames, units, timestamps, validity, provenance, and schema version. See [telemetry-contract.md](telemetry-contract.md) and the JSON Schema in `schemas/`.

### Processing pipeline
1. Structural and semantic validation.
2. Time ordering, gap detection, and synchronization assessment.
3. Calibration and frame transformation where required.
4. Derived parameters with explicit algorithm/version metadata.
5. Event segmentation.
6. Event metrics and visualizations.

Raw source data must remain recoverable. Never overwrite raw measurements with filtered or derived values.

### Analysis modules
- takeoff roll / rotation / liftoff
- touchdown / bounce / settling
- rollout / deceleration
- taxi vibration
- pitch, roll, and yaw oscillation indicators
- data-quality and sensor-health events

A detector should return event boundaries, metrics, confidence/quality indicators, and algorithm version. Avoid universal severity thresholds without aircraft-specific validation.

## 4. Coordinate frames and physics

Canonical body axes use FRD (forward, right, down). Every vector must identify its frame. Accelerometer samples represent specific force, not automatically earth-frame linear acceleration. Gyroscope samples are angular rates. Attitude requires an estimator or trusted source and must include estimator/source metadata.

Sensor placement is material: a panel- or cabin-mounted IMU can measure rotational and vibratory motion that differs from center-of-gravity motion. Record mounting location and orientation when known.

## 5. Sampling and time

Do not hard-code one universal sample rate. Preserve each source's native rate and timestamps. Processing stages may resample only when the method, target rate, and interpolation policy are recorded. Detect gaps and clock discontinuities rather than concealing them. FlightGear simulation time must not be conflated with wall-clock UTC.

## 6. Hardware boundary

The separate [FDLAS Hardware repository](https://github.com/CosmicIndustries/FDLAS-Hardware) owns sensor drivers, embedded acquisition, device-side calibration, clocking, power, storage, electronics, PCB, enclosure, and mounting documentation.

This software repository owns device protocol adapters and flight-event interpretation. Hardware is not required for the initial FlightGear-first development phase.

Useful hardware pages: [architecture](https://github.com/CosmicIndustries/FDLAS-Hardware/blob/main/docs/architecture.md), [requirements](https://github.com/CosmicIndustries/FDLAS-Hardware/blob/main/docs/requirements.md), [test plan](https://github.com/CosmicIndustries/FDLAS-Hardware/blob/main/docs/test-plan.md), [bench validation](https://github.com/CosmicIndustries/FDLAS-Hardware/blob/main/docs/bench-validation.md), and [prototype selection](https://github.com/CosmicIndustries/FDLAS-Hardware/blob/main/docs/prototype-selection.md).

## 7. SGDE relationship

Shared capabilities that prove reusable—scenario manifests, experiment orchestration, telemetry envelopes, replay services, and model/plugin interfaces—may later move into a dedicated SGDE platform repository. FDLAS-specific flight semantics and event analysis remain here. First priority is a working FlightGear vertical slice, not premature framework extraction.

## 8. Safety boundary

This project is experimental. It is not a certified flight data recorder, structural-load monitor, maintenance tool, or approved FOQA system. Flight-test use, aircraft installation, and operational decisions require appropriate independent review and authorization.