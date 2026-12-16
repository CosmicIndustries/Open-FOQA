# Changelog

This repository is a fork of JA3297/Open-FOQA that now holds the FDLAS software (Python package `fdlas`).

_Started 2026-12-16 under the Mandatory Change Documentation Protocol. Entries before that date were reconstructed from the git history and pull requests; anything marked **(inferred)** was not stated in a commit or PR and should be checked._

## 2026-12-16
- Added CHANGELOG.md, SYSTEM_STATE.md, DECISIONS.md and ROLLBACK.md (documentation only).

## 2026-12-15
- `4e16330`: fork reframed as FDLAS.
- FDLAS software architecture, initial telemetry contract, staged roadmap (`767cf1d`, `f940ae0`, `098b551`).
- Python package `fdlas` created with metadata (`26869ea`, `734087d`).
- Canonical telemetry JSON Schema (`8f58d03`) with Python CI for schema tests (`74ffa3b`, `55d3891`).
- Upstream placeholder audit and provenance (`5f2f5a1`); prototype decision and validation baseline (`0ec5e9e`).
- A cross-domain simulator platform vision was added (`db75318`) and then removed from scope (`4a73498`, `9a496f8`..`1aa7070`).
- Docs aligned to a FlightGear-first plan (`22f7a08`..`552102d`); README images and status (`5d576f7`); rename to Flight Dynamics and Loads Analysis System (`5db61d2`..`ea3530a`).
- Timekeeping and clock-provenance model, clock-domain architecture, optional clock provenance in the telemetry schema, with tests (`782c896`..`9681367`).
- Package metadata and identity corrected (`0169959`, `cce2cd0`).
