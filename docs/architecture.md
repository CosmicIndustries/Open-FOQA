# FDLAS Software Architecture

## 1. System role and development environment

FDLAS is the system being developed: a flight-dynamics acquisition, loads-analysis, and event-analysis system focused on aircraft motion and loading across takeoff, flight, landing, and rollout.

FlightGear, including the SimGear libraries it uses, is the initial development and simulation environment. It supplies repeatable simulated aircraft state for developing and testing FDLAS. It is not a separate FDLAS product objective, and FDLAS is not being redefined as a general-purpose simulator platform.

The immediate implementation is FlightGear-first: read-only telemetry acquisition, validation, replay, and flight-event analysis. Keep the FlightGear integration behind an adapter so FDLAS analysis logic remains testable against recorded fixtures.

## 2. Design principle

Separate acquisition from interpretation. Each source adapter translates its source into the same versioned telemetry contract. The analysis pipeline consumes canonical records and must not depend on whether the source was FlightGear or a physical recorder.

```text
FlightGear Property Tree ──> FlightGear adapter ──┐
                                                  ├─> Canonical telemetry
FDLAS hardware recorder ───> Device adapter ─────┘
       (separate repository; optional)             |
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
- `fdlas_device`: recorder file or stream ingestion; optional future implementation.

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

Do not hard-code one universal sample rate. Preserve each source's native rate and timestamps. Processing stages may resample only when the method, target rate, and interpolation policy are recorded. Detect gaps and clock discontinuities rather than concealing them.

FDLAS uses UTC as a common record-correlation reference, but preserves native source time and clock provenance. Use monotonic time for durations and latency, FlightGear simulation time for deterministic simulator replay, and mission elapsed time only relative to a declared session origin. Do not conflate these domains. Record clock source, synchronization state, UTC mapping uncertainty, and mapping method when known. Keep raw timestamps immutable; any aligned timeline is derived and auditable. See [Timekeeping and Clock Provenance](timekeeping.md).

## 6. Hardware boundary

The separate [FDLAS Hardware repository](https://github.com/CosmicIndustries/FDLAS-Hardware) owns sensor drivers, embedded acquisition, device-side calibration, clocking, power, storage, electronics, PCB, enclosure, and mounting documentation.

This software repository owns device protocol adapters and flight-event interpretation. Physical hardware is optional and is not required for the current FlightGear-based software milestones.

## 7. Development and validation sequence

1. Establish a known FlightGear build, aircraft configuration, and repeatable scenario.
2. Inspect actual Property Tree fields, units, rates, and timing behavior.
3. Implement and test the read-only FlightGear adapter.
4. Capture and validate canonical telemetry records.
5. Build deterministic replay and synchronized visualization.
6. Implement takeoff, touchdown, bounce, and rollout analysis with regression fixtures.
7. Compare repeated runs and document simulator/configuration limitations.

Do not claim that schema tests validate the FlightGear adapter or the physical meaning of mapped properties. Those require separate integration and semantic tests.

## 8. Safety boundary

This project is experimental. It is not a certified flight data recorder, structural-load monitor, maintenance tool, or approved FOQA system. Flight-test use, aircraft installation, and operational decisions require appropriate independent review and authorization.
