# Decisions

## 2026-12-15: reuse this fork for FDLAS
The Open-FOQA fork became the FDLAS software repository instead of starting a new one **(inferred from `4e16330`)**. Upstream Open-FOQA is not being contributed to.

## 2026-12-15: FlightGear first
FlightGear with SimGear is the initial development and simulation environment. It is a toolchain choice, not a change of project identity.

## 2026-12-15: no general-purpose simulator platform in scope
The cross-domain simulator platform vision was removed; FDLAS stays focused on acquisition, telemetry, event detection, replay and takeoff/landing analysis.

## 2026-12-15: clock provenance in telemetry
Telemetry records may carry optional clock provenance so data from different clock domains can be compared (`docs/timekeeping.md`).

## 2026-12-17: no absolute severity thresholds in event analysis
Landings, takeoffs and taxi stretches are reported as measured numbers and ranked only against the pilot's own earlier events. A hard-landing limit needs aircraft, sensor and mounting validation that doesn't exist yet. A test guards this.

## 2026-12-17: touchdown is the first contact of any wheel
A nose-wheel-only first contact counts as the touchdown, flagged `nose_first`. Found in a FlightGear test where the aircraft touched down on the nose wheel at 1.98 g and wheelbarrowed 1.6 s before the mains touched; a main-wheel-only rule had missed that impact.

## 2026-12-17: the FlightGear adapter lives in fgfs-mga
The recorder runs inside FlightGear and installs with the fgfs-mga launcher, so it is the `mga-fdlas` add-on there. It writes canonical records only; all interpretation stays in this package.

## 2026-12-17: event timing uses source time, not UTC
FlightGear simulation time (or a device's own clock) times events; UTC only correlates records, as `docs/timekeeping.md` requires.

## 2026-12-17: the analyzer reads from one folder only
SonarCloud rated PR #1's new code C for security because `iter_jsonl()` opened whatever path was typed on the command line. The owner chose to lock reads to one folder instead of accepting the finding. The folder is the add-on's export folder by default, so normal use needs no setup; `FDLAS_DATA_DIR` points it elsewhere (for example a hardware logger's card) while keeping a single folder. Report output (`--json`) is not limited.
