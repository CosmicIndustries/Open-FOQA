# FDLAS Timekeeping and Clock Provenance

## Purpose

FDLAS needs a consistent way to place telemetry samples and detected events on a timeline without assuming every source uses the same clock. This document defines the software-side time model for aircraft telemetry, simulator runs, replay, and event analysis.

This is an aircraft-data timekeeping model. It is not a planetary time service or an interplanetary clock-synchronization protocol.

## Time domains

| Domain | Meaning | Primary use |
|---|---|---|
| UTC capture time | Unix-epoch timestamp assigned at acquisition or ingestion | Cross-source indexing and human correlation |
| Native source time | Timestamp reported by the originating device or simulator | Preserve source timing and ordering |
| Monotonic time | Clock that advances within one host boot/session and is not stepped by wall-clock corrections | Durations, latency, timeouts, and interval measurement |
| Simulation time | FlightGear simulation timeline, including pause, rate changes, and reset behavior | Deterministic simulator replay and event timing |
| Mission elapsed time | Duration from a declared mission/session origin | Flight/event-relative timelines |
| Local civil time | Time-zone-rendered representation of an absolute instant | Operator display only |

UTC is the common external reference, not the source of truth for every duration. Use monotonic time for local intervals. Preserve simulation time as simulation time; never infer that a simulator second is one wall-clock second when the simulator is paused or running at a different rate.

## Record semantics

The existing `timestamp_ns` field remains the canonical UTC Unix-epoch timestamp for a record when a UTC estimate is available. For a live source, it represents the UTC capture/ingestion instant, not an implicit reinterpretation of the source's native clock.

The optional `time` object preserves source-clock context:

- `clock_id`: stable identifier for the clock instance or clock domain.
- `clock_source`: where the source time came from (system clock, GNSS, device RTC, FlightGear, imported data, or unknown).
- `timescale`: meaning of `source_timestamp_ns` (UTC, TAI, GPS, monotonic, simulation, mission elapsed, or other).
- `source_timestamp_ns`: unmodified native timestamp in nanoseconds when the source supplies one.
- `simulation_time_s` and `mission_elapsed_s`: explicit relative time coordinates when applicable.
- `utc_offset_estimate_ns`: estimated UTC-minus-source offset, only when that mapping is meaningful.
- `uncertainty_ns`: uncertainty of the UTC mapping, not a generic sensor accuracy value.
- `synchronization_state`: synchronized, holdover, unsynchronized, not applicable, or unknown.
- `mapping_method`: method used to establish the source-to-UTC mapping.

The existing `quality.clock_uncertainty_ns` field remains accepted for compatibility. New producers should populate `time.uncertainty_ns` when the uncertainty specifically describes the UTC mapping.

## Synchronization and ordering

1. Preserve the source timestamp and clock identity before normalization.
2. Capture a UTC estimate and its uncertainty independently.
3. Use monotonic timestamps for within-session durations and latency measurements.
4. Keep FlightGear simulation time separate from host wall-clock time; record pause, time-scale, and reset boundaries as session/run metadata.
5. Use mission elapsed time only with a declared origin and reset policy.
6. Detect clock steps, drift, wraparound, resets, gaps, and out-of-order samples. Flag them; do not silently rewrite raw timestamps.
7. When combining sources, estimate offsets and drift with an explicit method and uncertainty. Do not claim synchronization merely because timestamps share a numeric format.
8. Apply any corrected or aligned timeline as a derived view. Preserve original timestamps and document the transformation.

## Aircraft data considerations

A recorder RTC is a source clock, not automatically an accurate UTC reference. GNSS time, host time, and device RTC may have different accuracy and failure modes. Store the clock source, synchronization state, and uncertainty so analysis can distinguish a real aircraft event from a timing artifact.

For FDLAS event analysis, elapsed time between samples should come from a suitable monotonic or source-native time domain. UTC is used to correlate records and provide traceability. FlightGear replay should primarily follow simulation time, not the machine's current clock.

## Out of scope

The following are not part of current FDLAS milestones:

- Earth–Mars clock synchronization or planetary time transfer.
- Ephemeris-based interplanetary light-time correction.
- Relativistic coordinate-time transformations between planetary reference frames.
- A universal civil-time standard for off-world settlements.

Those topics belong in a separate aerospace/time-transfer research effort. FDLAS only establishes sound clock provenance and timestamp handling for its aviation telemetry requirements.
