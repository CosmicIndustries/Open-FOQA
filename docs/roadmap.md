# FDLAS Roadmap

## Phase 0 — Foundation

- [x] Establish software/hardware repository boundary.
- [x] Define initial architecture and telemetry contract draft.
- [x] Add machine-readable telemetry schema.
- [ ] Add schema validation tests and representative fixtures.
- [ ] Record upstream provenance and project license review.

## Phase 1 — FlightGear-first vertical slice

- [ ] Inspect FlightGear Property Tree fields available for the target PA28 configuration.
- [ ] Build a read-only FlightGear adapter.
- [ ] Capture timestamped ground speed, altitude, on-ground state, attitude/state fields where available.
- [ ] Export canonical JSONL records.
- [ ] Validate ordering, units, missing values, and timing gaps.
- [ ] Build a deterministic replay fixture from a controlled simulation scenario.

## Phase 2 — Event analysis

- [ ] Detect takeoff roll, rotation, and liftoff.
- [ ] Detect touchdown and post-contact settling.
- [ ] Add bounce and pitch-oscillation indicators.
- [ ] Analyze rollout deceleration.
- [ ] Add taxi vibration summaries.
- [ ] Attach detector version, confidence, and data-quality status to each event.

## Phase 3 — Recorder integration

- [ ] Finalize hardware-to-software transport/file protocol.
- [ ] Implement device adapter.
- [ ] Validate timestamp and coordinate-frame agreement.
- [ ] Add calibration and installation metadata ingestion.
- [ ] Test dropout, saturation, power-loss, and corrupted-record cases.

## Phase 4 — Analysis and presentation

- [ ] Flight/event timeline.
- [ ] Time-series plots with raw and derived channels clearly separated.
- [ ] Flight replay and event comparison.
- [ ] Exportable machine-readable reports.
- [ ] Aircraft/configuration-specific baselines after validation.

## Non-goals for the initial prototype

- No certified or airworthiness claim.
- No universal hard-landing threshold.
- No assumption that cockpit-mounted IMU measurements equal CG loads.
- No direct aircraft-system control or write access.
- No hardware purchase dependency for the first software milestone.
