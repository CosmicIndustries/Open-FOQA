# FlightGear Adapter — v0.1

The FlightGear adapter is a FlightGear add-on, `mga-fdlas`, kept with the other FlightGear
add-ons in [CosmicIndustries/fgfs-mga](https://github.com/CosmicIndustries/fgfs-mga)
(`launcher/addons/mga-fdlas`), because it runs inside FlightGear and installs with that
project's launcher. It only reads the property tree and writes canonical v0.1 records; all
analysis lives here.

## Output

`$FG_HOME/Export/fdlas/<YYYYMMDD-hhmmss>-<aircraft>.jsonl`, one record per sample, plus a
`.meta.json` sidecar with the FlightGear version, FDM, aircraft id, profile, airport, runway,
the property map and the maximum rate. A simulator reset (simulation time going backwards)
starts a new file. Replays are not recorded.

Sampling is once per FlightGear frame, at most `/sim/fdlas/rate-hz` (default 50) times a second.
The real rate is the frame rate, so it varies; each record carries `quality.sample_interval_ns`.

## Property map

| Record field | Property | Conversion |
|---|---|---|
| `time.simulation_time_s` | `/sim/time/elapsed-sec` | none |
| `timestamp_ns` | host clock (`systime()`) at the sample | s → ns; `synchronization_state: unsynchronized` |
| `flight_state.latitude_deg`, `longitude_deg` | `/position/latitude-deg`, `longitude-deg` | none |
| `flight_state.altitude_m`, `height_agl_m` | `/position/altitude-ft`, `altitude-agl-ft` | × 0.3048 |
| `flight_state.ground_speed_mps` | `/velocities/groundspeed-kt` | × 0.514444 |
| `flight_state.indicated_airspeed_mps` | `/instrumentation/airspeed-indicator/indicated-speed-kt` (else `/velocities/airspeed-kt`, flagged `ias_from_fdm_airspeed`) | × 0.514444 |
| `flight_state.vertical_speed_mps` | `/velocities/vertical-speed-fps` | × 0.3048 |
| `flight_state.gear[]` | `/gear/gear[n]/wow`, roles from the add-on's aircraft profile | bool |
| `flight_state.controls` | `/controls/engines/engine[0]/throttle`, `/controls/flight/flaps` | none |
| `imu.accelerometer.specific_force_mps2` | `/accelerations/pilot/{x,y,z}-accel-fps_sec` | × 0.3048 |
| `imu.gyroscope.angular_rate_rad_s` | `/orientation/{roll,pitch,yaw}-rate-degps` | × π/180 |
| `derived.attitude_euler_rad` | `/orientation/{roll,pitch,heading}-deg` | × π/180, method `flightgear_property_tree` |

Every record has `source.type: flightgear` and the quality flag `simulated`.

## What has been checked

In FlightGear 2020.3.18 (Ubuntu package, JSBSim c172p at PHNL, headless under Xvfb), with the
add-on's test driver flying one circuit:

- Every record passed the v0.1 JSON Schema.
- At rest the accelerometer read `[+0.77, −0.01, −9.76] m/s²` with the nose 4.5° up, which is
  gravity resolved into FRD body axes (`g·sin θ` forward, `−g·cos θ` down): the FlightGear pilot
  accelerations are specific force in FRD with no sign change needed.
- The add-on's live summary and this package's analysis of the same file agreed on lift-off
  speed, touchdown peak nz, sink rate and bounce count; their roll distances differed by about
  1 % because the live version starts the roll at 3 kt and this package also counts a standing
  start.
- Software rendering ran at about 7 frames a second, so that recording is about 7 Hz and carries
  `low_sample_rate_peaks_may_be_missed`.

## Not yet checked

- FlightGear 2024.1.7 on the ROCK 5B+ with the PA-28-161 (YASim or JSBSim), at the board's real
  frame rate. The pilot-acceleration and rate properties are FDM-provided and should behave the
  same, but that has to be seen, not assumed.
- Whether `/orientation/*-rate-degps` are body rates (p, q, r) for every FDM. They are for
  JSBSim; YASim aircraft should be checked.
- Peak capture: FlightGear's FDM runs faster than the frame rate, and the add-on sees only one
  value per frame, so short touchdown spikes are under-sampled. A higher-rate path (an FDM-side
  peak hold or a protocol output) is future work.
