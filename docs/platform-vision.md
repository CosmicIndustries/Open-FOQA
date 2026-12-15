# SimGear Development Environment — Platform Vision

**Working title:** SimGear Development Environment (SGDE)
**Initial runtime:** FlightGear
**First engineering vertical slice:** FDLAS flight dynamics and landing analysis

> Naming note: FlightGear already contains an upstream software library named SimGear. SGDE is a working project label for our broader development environment, not that upstream library or an official FlightGear component. Choose a distinct public name before release.

## Mission

Evolve the FlightGear-based environment into a reusable development simulator for designing, integrating, testing, and analyzing inventions—not merely a flight simulator or single-purpose flight-data recorder.

FlightGear is the initial host because the first vertical slice is aviation. The architecture must not make aviation assumptions mandatory for future projects.

## One platform, multiple domain modules

```text
             SGDE — DEVELOPMENT SIMULATOR
  Project/workspace management • experiment definitions
  Scenario runner • simulation time • telemetry • replay
  Data contracts • validation • comparison • reporting
  Model/plugin interfaces • hardware/software bridges
                         |
                 Runtime / adapters
                         |
              FlightGear + SimGear libraries
                         |
          +--------------+------------------+
          |              |                  |
       Aviation      Mechanical/energy   Future domains
       FDLAS          fluid systems       electronics
       aircraft       structures          robotics
          |
    FDLAS software + optional FDLAS hardware
```

The diagram is a target architecture, not a description of implemented functionality.

## Platform capabilities to develop

### Model and system workspace
- Organize projects, subsystems, components, interfaces, and revisions.
- Store assumptions, units, coordinate frames, parameters, and model provenance.
- Support system block diagrams and dependency relationships.
- Keep model configuration separate from executable simulation code.

### Simulation runtime
- Define simulation time, step behavior, event scheduling, and deterministic replay where feasible.
- Support coupled models with explicit interface contracts.
- Provide scenario setup, initial conditions, boundary conditions, and parameter sweeps.
- Make solver choice and model fidelity explicit.

### Experiment and test framework
- Define hypotheses, input profiles, controlled variables, expected ranges, and acceptance criteria.
- Run repeatable scenarios and regression suites.
- Inject faults and disturbances deliberately.
- Separate simulated, measured, estimated, and reference values.

### Telemetry and observability
- Common time-series/event data model with domain-specific extensions.
- Source identity, units, frames, calibration, timestamps, uncertainty, and quality flags.
- Live inspection, synchronized plots, event timelines, replay, and comparison.
- Open, documented exports; preserve raw data.

### Hardware/software integration
- Simulator-to-software interfaces.
- Software-in-the-loop (SIL) and hardware-in-the-loop (HIL) adapters.
- Sensor and actuator emulation.
- Physical device ingestion through explicit safety boundaries.
- No automatic authority to command real-world equipment.

### Engineering analysis
- Domain-specific solvers and analysis packages.
- Parameter estimation, sensitivity analysis, uncertainty propagation, and optimization.
- Model-versus-measurement residuals and validation reports.
- Reproducible results from recorded inputs and configurations.

## FlightGear-first development path

1. Launch a known aircraft/configuration and controlled scenario.
2. Read FlightGear Property Tree values through a read-only adapter.
3. Record timestamped source values and simulator metadata.
4. Normalize them into the FDLAS telemetry contract.
5. Replay and visualize the same scenario.
6. Add landing/takeoff analysis and regression fixtures.
7. Compare aircraft configurations, weather, mass, CG, and control inputs.
8. Extract reusable runtime and experiment abstractions only after the vertical slice works.

Do not build a generic framework before a real vertical slice demonstrates which abstractions are useful.

## FDLAS is the first domain module

FDLAS owns flight-dynamics telemetry semantics and landing/takeoff analysis. It consumes FlightGear simulation data first and may later consume independent hardware data. Its hardware recorder is optional and is not a prerequisite for initial development.

## Architecture guardrails

- Do not fork or rename FlightGear/SimGear upstream components casually.
- Keep upstream integrations behind adapters; minimize invasive core changes.
- Prefer plugins and documented APIs over hard-coded cross-project dependencies.
- Preserve FlightGear's flight-simulation role while adding development tooling around it.
- Keep future domains independent of aircraft-specific units, frames, equations, and assumptions.
- Every model declares units, frames, fidelity, valid operating range, assumptions, and limitations.
- Simulation output does not prove real-world safety or performance without independent validation.
- Maintain clear boundaries between simulation, bench hardware, HIL, and real-world operation.

## Repository strategy

Keep the existing FDLAS repositories intact:
- [FDLAS software](https://github.com/CosmicIndustries/Open-FOQA)
- [FDLAS hardware](https://github.com/CosmicIndustries/FDLAS-Hardware)

As the platform grows, create a dedicated SGDE platform repository for shared runtime interfaces, project/workspace management, experiment orchestration, common telemetry infrastructure, and cross-domain tooling. Domain modules remain separate and depend on stable platform contracts. Do not move FDLAS code until the boundary is proven by working integration.

## Milestones

1. **FlightGear baseline:** pin FlightGear version, build, aircraft, Property Tree interface, and scenario control path.
2. **Read-only telemetry vertical slice:** capture, validate, replay, and visualize a deterministic flight scenario.
3. **Experiment harness:** define scenario manifests, parameter sets, run metadata, and repeatable comparisons.
4. **FDLAS module:** implement takeoff/landing event analysis against recorded simulation data.
5. **Platform extraction:** identify genuinely reusable services and interfaces.
6. **Second-domain proof:** port one non-aviation invention model to test domain neutrality.
7. **HIL boundary:** define safe, permissioned interfaces for physical sensors/actuators; do not assume direct control.

## Open architecture decisions

- Whether FlightGear remains the long-term 3D host or becomes one adapter among several.
- How much of upstream SimGear is reused versus wrapped.
- Simulation scheduler and deterministic stepping strategy.
- Model/plugin API and language boundaries.
- Shared telemetry envelope versus domain-specific schemas.
- Scenario manifest and experiment provenance format.
- Embedded, linked-library, or external co-simulation solver strategy.

Decide these through small working prototypes, not speculation.