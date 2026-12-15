# Telemetry Contract — Draft v0.1

This document establishes the first shared interface for FDLAS. The first producer is FlightGear simulation telemetry. A future independent FDLAS recorder may also map into this contract. The broader SGDE platform may later define a domain-neutral telemetry envelope while FDLAS retains aviation-specific semantics.

See [SGDE Platform Vision](platform-vision.md) and [FDLAS Software Architecture](architecture.md).

## Contract requirements
- Every record declares a schema version and source.
- Timestamps are UTC Unix epoch nanoseconds when available; simulation time and wall-clock time must not be conflated.
- Every measurement includes a unit and frame/convention where applicable.
- Missing values are omitted or null; zero must never mean unknown.
- Raw sensor data and derived values remain distinct.
- Validity, saturation, and data-quality flags are explicit.
- Native source rates are preserved; no implicit resampling.
- Simulator-originated values are labeled as simulated state, not physical sensor measurements.

## Coordinate convention

Body-frame vectors use FRD: X positive forward, Y positive right, Z positive down. Angular-rate components are about corresponding positive body axes. Attitude conventions must be specified separately by the source/estimator.

## Initial record shape

The normative machine-readable shape is [telemetry-v0.1.schema.json](../schemas/telemetry-v0.1.schema.json).

Top-level fields include schema version, timestamp, source, optional aircraft metadata, optional flight state, optional raw IMU data, and optional derived quantities with method/provenance.

## Specific force vs acceleration

An accelerometer measures specific force. Preserve raw values as `specific_force_mps2`. If gravity-compensated linear acceleration is calculated, store it separately as `linear_acceleration_mps2` and record estimator/algorithm and frame. Never silently relabel specific force as translational acceleration or landing G.

## Source and session metadata

For physical sensor records, retain sensor model, serial/firmware version, sample rate, range, calibration version, mounting location/orientation, and clock source. For FlightGear records, retain simulator version, aircraft/model revision, scenario identifier, property source, simulation time, and run configuration. Until a session envelope exists, use sidecar metadata rather than dropping provenance.

## Compatibility policy

A breaking semantic change requires a new schema major version. Additive optional fields may be introduced in a minor version. Consumers must reject unsupported major versions and report unknown optional fields without failing unnecessarily.