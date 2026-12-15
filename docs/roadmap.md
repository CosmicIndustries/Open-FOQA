# FDLAS Roadmap

FDLAS is the project being developed. FlightGear/SimGear provide the initial development and simulation environment; they are not a separate platform deliverable. The current priority is a working FDLAS software path using repeatable FlightGear scenarios. Physical recorder hardware is deferred and optional.

## Phase 0 — Foundation
- [x] Establish software/hardware repository boundary.
- [x] Define initial architecture and telemetry contract draft.
- [x] Specify UTC, native-source, monotonic, simulation, and mission-relative time domains.
- [x] Add machine-readable telemetry schema.
- [x] Add schema validation tests and representative fixtures.
- [x] Add GitHub Actions test workflow.
- [x] Record upstream provenance and project license review.
- [ ] Review telemetry semantics against actual FlightGear Property Tree values.

## Phase 1 — FlightGear integration
- [ ] Pin the FlightGear version/build and target PA28 configuration.
- [ ] Inspect actual Property Tree fields, units, and update rates.
- [ ] Define deterministic scenario setup and run metadata.
- [ ] Build a read-only FlightGear adapter.
- [ ] Capture UTC acquisition timestamps alongside native FlightGear simulation time and source metadata.
- [ ] Export canonical JSONL records.
- [ ] Validate ordering, units, missing values, timing gaps, clock discontinuities, and synchronization uncertainty.
- [ ] Build a deterministic replay fixture from a controlled scenario.
- [ ] Plot synchronized channels and compare repeated runs.

## Phase 2 — FDLAS event analysis
- [ ] Detect takeoff roll, rotation, and liftoff.
- [ ] Detect touchdown and post-contact settling.
- [ ] Add bounce and pitch-oscillation indicators.
- [ ] Analyze rollout deceleration.
- [ ] Add taxi vibration summaries.
- [ ] Attach detector version, confidence, and data-quality status to each event.
- [ ] Add regression scenarios for event detectors.

## Phase 3 — FDLAS analysis and reporting
- [ ] Define event metrics and report formats for takeoff, touchdown, bounce, and rollout.
- [ ] Add synchronized plots and event timelines.
- [ ] Compare repeated runs and aircraft/configuration variants.
- [ ] Record assumptions, limitations, and data-quality warnings in reports.
- [ ] Validate analysis against controlled simulator scenarios and documented expected behavior.

## Phase 4 — Optional recorder integration
- [ ] Finalize hardware-to-software transport/file protocol.
- [ ] Implement device adapter.
- [ ] Validate timestamp and coordinate-frame agreement.
- [ ] Add calibration and installation metadata ingestion.
- [ ] Test dropout, saturation, power-loss, and corrupted-record cases.

Hardware is not a prerequisite for Phases 1–3.

## Non-goals for the current FDLAS milestones
- No general-purpose engineering simulator platform.
- No certified or airworthiness claim.
- No universal hard-landing threshold.
- No assumption that cockpit-mounted IMU measurements equal CG loads.
- No direct aircraft-system control or write access.
- No hardware purchase dependency.
- No premature abstraction beyond what FDLAS requires.
