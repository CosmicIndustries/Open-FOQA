# System state

_Last updated 2026-12-17._

- `main` head before these docs: `cce2cd0` (2026-12-15).
- Package: `fdlas` 0.1.0 (`pyproject.toml`), Python 3.10 or newer, no runtime dependencies; dev extras `pytest` and `jsonschema`.
- Contents: `src/` package, `schemas/` telemetry JSON Schema, `tests/`, `docs/` (architecture, roadmap, telemetry contract, timekeeping).
- CI: `.github/workflows/tests.yml` runs the schema tests and, on branch `fdlas-event-analysis`, the event-analysis tests.
- Event analysis (`fdlas-event-analysis` branch): `python -m fdlas analyze RUN.jsonl`. Reads only from the FDLAS data folder (`$FDLAS_DATA_DIR`, else `$FG_HOME/Export/fdlas`, else `~/.fgfs/Export/fdlas`). Checked against synthetic circuits and one FlightGear 2020.3 c172p recording; not against FlightGear 2024.1.7 on the ROCK 5B+ or any real aircraft.
- Status: early architecture and software foundation; no flight-test validation or certified function is claimed (README).
- Physical hardware lives in `CosmicIndustries/FDLAS-Hardware`.
