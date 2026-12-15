# FDLAS Software Architecture

## 1. Design principle

Separate acquisition from interpretation. Each source adapter translates its source into the same versioned telemetry contract. The analysis pipeline consumes canonical records and must not depend on whether the source was FlightGear or a physical recorder.

```text
FlightGear Property Tree ──> FlightGear adapter ──┐
                                                  ├─> Canonical telemetry
FDLAS hardware recorder ───> Device adapter ──────┘
       (separate repository)                         │
                                                    ▼
                                      Validation / normalization
                                                    │
                                                    ▼
                                       Event detection + analysis
                                                    │
                                ┌───────────────────┼──────────────────┐
                                ▼                   ▼                  ▼
                              Replay              Reports            Export
```

## 2. Components

### Source adapters

Adapters own source-specific concerns:
- Read or receive source data.
- Preserve source timestamps and source identifiers.
- Map source axes, units, and status flags.
- Report missing, stale, invalid, or saturated measurements.
- Emit canonical records without silently inventing values.

Initial adapters:
- `flightgear`: FlightGear Property Tree / Nasal bridge.
- `fdlas_device`: recorder file or stream ingestion.

### Telemetry contract

The contract defines coordinate frames, units, timestamps, validity, provenance, and schema version. See [telemetry-contract.md](telemetry-contract.md) and the JSON Schema in `schemas/`.

### Processing pipeline

Processing is staged and reproducible:
1. Structural and semantic validation.
2. Time ordering, gap detection, and synchronization assessment.
3. Calibration and frame transformation where required.
4. Derived parameters with explicit algorithm/version metadata.
5. Event segmentation.
6. Event metrics and visualizations.

Raw source data must remain recoverable. Never overwrite raw measurements with filtered or derived values.

### Analysis modules

Keep event detectors independent and testable:
- takeoff roll / rotation / liftoff
- touchdown / bounce / settling
- rollout / deceleration
- taxi vibration
- pitch, roll, and yaw oscillation indicators
- data-quality and sensor-health events

A detector should return event boundaries, metrics, confidence/quality indicators, and the algorithm version. Avoid universal severity thresholds without aircraft-specific validation.

## 3. Coordinate frames and physics

Canonical body axes use FRD (forward, right, down). Every vector must identify its frame.

Accelerometer samples represent specific force in the sensor/body frame. They are not automatically earth-frame linear acceleration and must not be labelled simply as "G" without stating the transformation and convention. Gyroscope samples are angular rates. Attitude requires an estimator or a trusted source and must include estimator/source metadata.

Sensor placement is material: a panel- or cabin-mounted IMU can measure rotational and vibratory motion that differs from center-of-gravity motion. FDLAS must record mounting location and orientation as installation metadata when known.

## 4. Sampling and time

Do not hard-code one universal sample rate. Preserve each source's native rate and timestamps. Processing stages may resample only when the method, target rate, and interpolation policy are recorded. Detect gaps and clock discontinuities rather than concealing them.

## 5. Hardware boundary

The separate hardware repository owns:
- sensor and GNSS drivers
- embedded acquisition and buffering
- device-side calibration
- clock and timestamp implementation
- power and storage
- electronics, PCB, enclosure, and mounting documentation

This software repository owns device protocol adapters and all flight-event interpretation.

## 6. Safety boundary

This project is experimental. It is not a certified flight data recorder, structural-load monitor, maintenance tool, or approved FOQA system. Flight-test use, aircraft installation, and operational decisions require appropriate independent review and authorization.
