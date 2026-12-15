# Telemetry Contract — Draft v0.1

This document establishes the first shared interface between FlightGear and future FDLAS recorder hardware. It is a draft and may change before a stable release.

## Contract requirements

- Every record declares a schema version and source.
- Timestamps are UTC Unix epoch nanoseconds when available.
- Every measurement includes a unit and frame/convention where applicable.
- Missing values are omitted or null; zero must never be used to mean "unknown".
- Raw sensor data and derived values remain distinct.
- Validity, saturation, and data-quality flags are explicit.
- Native source rates are preserved; no implicit resampling.

## Coordinate convention

Body-frame vectors use FRD:
- X positive forward
- Y positive right
- Z positive down

Angular-rate components are about the corresponding positive body axes. Attitude conventions must be specified separately by the source/estimator. Do not infer attitude from gyro rates alone.

## Initial record shape

The normative machine-readable shape is [telemetry-v0.1.schema.json](../schemas/telemetry-v0.1.schema.json).

Top-level fields:
- `schema_version`: contract version.
- `timestamp_ns`: UTC Unix epoch nanoseconds.
- `source`: acquisition source identifier.
- `aircraft`: optional aircraft identity/configuration metadata.
- `flight_state`: optional source-provided state, such as on-ground, position, altitude, and speed.
- `imu`: optional raw accelerometer and gyroscope samples with units and FRD frame.
- `derived`: optional explicitly derived quantities, each with method/provenance.

## Specific force vs acceleration

An accelerometer measures specific force. A stationary accelerometer's output depends on its axis orientation and sign convention. Therefore:
- Preserve raw accelerometer values as `specific_force_mps2`.
- If a gravity-compensated linear acceleration is calculated, store it separately as `linear_acceleration_mps2`.
- Record the estimator/algorithm and frame used.
- Never silently relabel specific force as translational acceleration or "landing G".

## Sensor and installation metadata

A session-level metadata record should eventually include sensor model, serial/firmware version, sample rate, range, calibration version, mounting location/orientation, and clock source. Until the session envelope is implemented, adapters should retain this information in sidecar metadata and avoid dropping it.

## Compatibility policy

A breaking semantic change requires a new schema major version. Additive optional fields may be introduced in a minor version. Consumers must reject unsupported major versions and report unknown optional fields without failing unnecessarily.
