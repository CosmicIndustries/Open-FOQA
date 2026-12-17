# Changelog

This repository is a fork of JA3297/Open-FOQA that now holds the FDLAS software (Python package `fdlas`).

_Started 2026-12-16 under the Mandatory Change Documentation Protocol. Entries before that date were reconstructed from the git history and pull requests; anything marked **(inferred)** was not stated in a commit or PR and should be checked._

## 2026-12-17 (merge of PR #1)
Mandatory Change Documentation Protocol record. Rollback point before this work: `b1ad188` (`main`).
- At the owner's ask, merged PR #1 (branch `fdlas-event-analysis`, head `cf664cd`) into `main` with a merge commit, alongside the `mga-fdlas` add-on merging into CosmicIndustries/fgfs-mga `main` (fgfs-mga PR #17). No conflicts.
- Tests: 49 pass (Python 3.13 locally; CI green on 3.10, 3.11, 3.12). New check: `python -m fdlas analyze` on a recording made by `mga-fdlas` in FlightGear 2024.1.7 (cloud bench, Warrior, PHNL 08L): takeoff roll 1151 ft, lift-off 64 KIAS; touchdown 53 KIAS and 329 ft/min (the bench driver's own reading: 52 KIAS, 269 ft/min). It flagged one bounce and a 3.36 g peak that the bench driver does not report; not checked further.
- Seen, not changed: the add-on left a second, empty recording when FlightGear quit (`.jsonl` of 0 bytes with its `.meta.json`). The analyzer reports "no records" for it.

## 2026-12-17
Branch `fdlas-event-analysis` (off `b1ad188`):
- Reads locked to one folder (owner's choice after SonarCloud's path-traversal finding on PR #1): `telemetry.data_dir()` (`$FDLAS_DATA_DIR`, else `$FG_HOME/Export/fdlas`, else `~/.fgfs/Export/fdlas`), `resolve_in_data_dir()`, and a check in `iter_jsonl()` that refuses any real path outside it. `load_jsonl`/`iter_jsonl` take an optional `root`. The CLI resolves RUN and `--history` in the folder; a bare name is looked up there. Was: any path the user typed. New tests in `tests/test_data_folder.py` (8); 49 tests pass on Python 3.10 to 3.13.
- Added event analysis: `src/fdlas/telemetry.py` (load JSONL/JSONL.gz, channels, gap and clock-step checks, split at clock resets), `src/fdlas/events.py` (takeoff, landing with bounces/settling/rollout, taxi; detector version, flags and confidence on each event), `src/fdlas/compare.py` (rank an event against the pilot's own history), `src/fdlas/report.py` (text report in kt/ft/fpm), `src/fdlas/__main__.py` (`python -m fdlas analyze|validate`), `src/fdlas/synthetic.py` (deterministic circuits with known truth).
- Schema: optional `flight_state.height_agl_m`, `flight_state.gear[]`, `flight_state.controls` (additive; still v0.1).
- Tests: `tests/test_events.py` (15 tests on synthetic circuits) and `tests/test_flightgear_fixture.py` (6 tests on two FlightGear 2020.3 c172p circuits recorded by the mga-fdlas add-on, in `tests/fixtures/`, checked against the add-on's live monitor). 41 tests pass.
- Docs: `docs/event-analysis.md`, `docs/flightgear-adapter.md`; roadmap, telemetry contract and README updated. `.gitignore` now ignores Python caches and egg-info.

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
