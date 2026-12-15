# FDLAS Roadmap

FDLAS is the first aviation-domain module in the broader SimGear Development Environment (SGDE) direction. Initial development is **FlightGear-first**; physical recorder hardware is deferred and optional.

See [SGDE Platform Vision](platform-vision.md) for the cross-domain development simulator strategy.

## Phase 0 — Foundation
- [x] Establish software/hardware repository boundary.
- [x] Define initial architecture and telemetry contract draft.
- [x] Add machine-readable telemetry schema.
- [x] Add schema validation tests and representative fixtures.
- [x] Add GitHub Actions test workflow.
- [x] Record upstream provenance and project license review.
- [ ] Review telemetry semantics against actual FlightGear Property Tree values.

## Phase 1 — FlightGear-first vertical slice
- [ ] Pin the FlightGear version/build and target PA28 configuration.
- [ ] Inspect actual Property Tree fields and update rates.
- [ ] Define deterministic scenario setup and run metadata.
- [ ] Build a read-only FlightGear adapter.
- [ ] Capture timestamped simulator state and source metadata.
- [ ] Export canonical JSONL records.
- [ ] Validate ordering, units, missing values, and timing gaps.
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

## Phase 3 — Experiment framework extraction
- [ ] Define scenario manifests and parameter sets.
- [ ] Record model/configuration versions, initial conditions, environment, and run provenance.
- [ ] Add repeatable parameter sweeps and result comparison.
- [ ] Separate generic experiment orchestration from aviation-specific analysis.
- [ ] Validate the abstraction against one non-aviation invention model before committing to a platform API.

## Phase 4 — Optional recorder integration
- [ ] Finalize hardware-to-software transport/file protocol.
- [ ] Implement device adapter.
- [ ] Validate timestamp and coordinate-frame agreement.
- [ ] Add calibration and installation metadata ingestion.
- [ ] Test dropout, saturation, power-loss, and corrupted-record cases.

Hardware is not a prerequisite for Phases 1–3.

## Phase 5 — Broader development simulator
- [ ] Extract stable shared runtime and plugin interfaces.
- [ ] Add project/workspace and component model organization.
- [ ] Add common experiment, telemetry, replay, and reporting services.
- [ ] Define adapters for additional simulation engines and engineering solvers.
- [ ] Add a second domain module to test domain neutrality.
- [ ] Establish software-in-the-loop and hardware-in-the-loop boundaries.

## Non-goals for the initial FlightGear milestone
- No certified or airworthiness claim.
- No universal hard-landing threshold.
- No assumption that cockpit-mounted IMU measurements equal CG loads.
- No direct aircraft-system control or write access.
- No hardware purchase dependency.
- No premature generic framework before a working aviation vertical slice.