# Decisions

## 2026-12-15: reuse this fork for FDLAS
The Open-FOQA fork became the FDLAS software repository instead of starting a new one **(inferred from `4e16330`)**. Upstream Open-FOQA is not being contributed to.

## 2026-12-15: FlightGear first
FlightGear with SimGear is the initial development and simulation environment. It is a toolchain choice, not a change of project identity.

## 2026-12-15: no general-purpose simulator platform in scope
The cross-domain simulator platform vision was removed; FDLAS stays focused on acquisition, telemetry, event detection, replay and takeoff/landing analysis.

## 2026-12-15: clock provenance in telemetry
Telemetry records may carry optional clock provenance so data from different clock domains can be compared (`docs/timekeeping.md`).
