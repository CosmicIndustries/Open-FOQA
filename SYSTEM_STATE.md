# System state

_Last updated 2026-12-17._

- `main` head before these docs: `cce2cd0` (2026-12-15).
- Package: `fdlas` 0.1.0 (`pyproject.toml`), Python 3.10 or newer, no runtime dependencies; dev extras `pytest` and `jsonschema`.
- Contents: `src/` package, `schemas/` telemetry JSON Schema, `tests/`, `docs/` (architecture, roadmap, telemetry contract, timekeeping).
- CI: `.github/workflows/tests.yml` runs the schema tests and, on `main`, the event-analysis tests.
- Event analysis (on `main` since the 2026-12-17 merge of PR #1; rollback point `b1ad188`): `python -m fdlas analyze RUN.jsonl`. Reads only from the FDLAS data folder (`$FDLAS_DATA_DIR`, else `$FG_HOME/Export/fdlas`, else `~/.fgfs/Export/fdlas`). Checked against synthetic circuits and FlightGear 2020.3 c172p recordings and one FlightGear 2024.1.7 Warrior recording from the cloud bench; not against FlightGear 2024.1.7 on the ROCK 5B+ or any real aircraft.
- Status: early architecture and software foundation; no flight-test validation or certified function is claimed (README).
- Physical hardware lives in `CosmicIndustries/FDLAS-Hardware`.
