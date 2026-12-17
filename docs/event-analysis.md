# FDLAS Event Analysis — v0.1.0

`fdlas.events` finds takeoffs, landings (with bounces and rollout) and taxi stretches in one
recording of canonical telemetry. It is aircraft-independent: the gear roles come from the
records (`flight_state.gear[].role`), not from an aircraft table.

```bash
python -m fdlas validate run.jsonl                       # schema check
python -m fdlas analyze run.jsonl                        # text report
python -m fdlas analyze run.jsonl --history . --json report.json
```

## Where it reads from

The analyzer opens runs only inside the FDLAS data folder:

1. `$FDLAS_DATA_DIR`, if set;
2. otherwise `$FG_HOME/Export/fdlas`, the folder the mga-fdlas add-on writes to;
3. otherwise `~/.fgfs/Export/fdlas` (the `FG_HOME` that fgfs-mga uses).

A bare or relative name (`run.jsonl`, `.` for `--history`) is looked up in that folder. Absolute
paths, `..` and symlinks are followed first, and the result must still be inside the folder, or
the command stops with "outside the FDLAS data folder" (exit 2). `--json` output can go anywhere.

`--history` compares each event with the same kind of event in the other `.jsonl` files in that
folder ("rougher than 7 of 9"). That is the only severity judgement FDLAS makes.

## Rule: no absolute severity limits

There is no hard-landing, hard-takeoff or rough-taxi threshold, and the test suite checks that
none creeps in. A limit needs aircraft-specific, sensor-specific and mounting-specific
validation, and a manufacturer's load limit where one exists. Until then FDLAS reports measured
numbers and the pilot's own comparison.

## Inputs used

| Channel | Record field | Needed for |
|---|---|---|
| ground contact | `flight_state.gear[]` (`role`, `wow`), else `flight_state.on_ground` | every event; without it the run gets one `data_quality` event and nothing else |
| nose-gear contact | `flight_state.gear[]` with `role: nose` | rotation, nose-first touchdown |
| ground speed | `flight_state.ground_speed_mps` | roll start, distances, rollout end, taxi |
| airspeed | `flight_state.indicated_airspeed_mps` | rotation / lift-off / touchdown speeds |
| vertical speed | `flight_state.vertical_speed_mps` (else `height_agl_m` slope) | sink rate |
| throttle | `flight_state.controls.throttle_norm` | roll start, touch-and-go |
| specific force | `imu.accelerometer.specific_force_mps2` | peaks, roughness, deceleration |
| angular rate | `imu.gyroscope.angular_rate_rad_s` | rotation rate, oscillation, settling |
| attitude | `derived.attitude_euler_rad` `[roll, pitch, yaw]` | pitch/bank at touchdown, heading wander, rotation fallback |

`nz` is derived as `-specific_force_z / g0` (+1 g at rest). It is what an accelerometer at the
sensor's location reads, not a CG load factor; a seat-mounted or panel-mounted sensor sees
rotation and vibration that the CG does not.

Event timing uses the source's own timeline (`time.simulation_time_s` for FlightGear), not UTC.
A clock that steps backwards (a simulator reset, a device reboot) splits the run and is reported.
Gaps longer than 5× the median sample interval (and at least 0.5 s) are reported, never filled.

## Event definitions

**Flight**: an airborne stretch (no main or tail wheel loaded) at least `min_airborne_s` long
(5 s). Shorter airborne stretches are bounces (after a touchdown) or skips (during a takeoff
roll).

**Takeoff** (`t_start` = roll start, `t_end` = lift-off): lift-off is the first airborne sample of
a flight. The roll start is found by walking back from lift-off while the aircraft is on the
ground, faster than `roll_start_gs_mps` (3 kt) and, when throttle is recorded, at or above
`takeoff_throttle` (0.6); then back through a standing start (throttle up, wheels turning). A
takeoff whose roll began without the aircraft slowing below `rollout_end_gs_mps` since the
previous touchdown is flagged `touch_and_go`. Rotation is the first sample with the nose wheel
unloaded and the mains loaded; without nose-gear data, the first sample with pitch
`rotation_pitch_rise_deg` (2°) above the roll's median pitch.

Metrics: roll distance (ground-speed integral) and time, rotation and lift-off airspeed, lift-off
ground speed and pitch, peak pitch rate from rotation to lift-off, vertical roughness during the
roll (standard deviation of nz), lateral RMS, peak yaw rate, heading wander (max − min heading),
mean climb rate over the first 5 s, number of skips.

**Landing** (`t_start` = touchdown, `t_end` = end of rollout): touchdown is the first main-wheel
contact after a flight. Metrics:

- touchdown airspeed and ground speed, pitch and bank
- sink rate: mean descent rate over the last `sink_window_s` (0.5 s) before touchdown, and the
  last sample's descent rate
- peak nz and peak |ny| from 0.5 s before to 1.5 s after touchdown; peak |p|, |q|, |r| after
- nose-gear delay: seconds from mains to nose contact; negative and flagged `nose_first` when the
  nose was loaded before the mains; `nose_with_mains_same_sample` when both first show in one
  sample (the order can't be told at that sample rate)
- bounces: each airborne stretch shorter than a flight that starts within `bounce_window_s` (6 s)
  of touchdown, with its airborne time, height and the peak nz at re-contact
- pitch / roll oscillation: alternating-sign pitch-rate (roll-rate) swings beyond 3 °/s (5 °/s)
  in the 4 s after touchdown; two or more swings set the flag
- settling time: until |nz − 1| ≤ 0.1 g and |q| ≤ 2 °/s hold for 1 s
- rollout, from the last re-contact to ground speed below `rollout_end_gs_mps` (10 kt), power up
  again (`followed_by_takeoff`) or the end of the recording: distance, time, mean and peak
  deceleration, lateral RMS, peak yaw rate, heading wander

**Taxi**: on-ground stretches outside takeoff rolls and rollouts, between 2 and 30 kt, at least
3 s long: duration, distance, top speed, vertical roughness (standard deviation of nz), peak
|nz − 1|, lateral RMS.

The numbers in brackets are segmentation settings (`fdlas.events.DetectorConfig`). They decide
where an event starts and ends, not how severe it was.

## Flags and confidence

Every event lists flags (`bounced`, `nose_first`, `touch_and_go`, `simulated_data`,
`low_sample_rate_peaks_may_be_missed`, `missing_<channel>`, ...) and a confidence of `high`,
`medium` or `low` from how many of its input channels were present. Above a 50 ms median sample
interval, short peaks such as touchdown nz may fall between samples, and the flag says so.

## Tests

`tests/test_events.py` runs the detector on deterministic synthetic circuits from
`fdlas.synthetic` (known roll distance, touchdown time, sink rate, peak, bounce, nose-first and
touch-and-go cases) and checks the results against that truth. `tests/test_flightgear_fixture.py`
runs it on a recording made by the FlightGear add-on in FlightGear 2020.3 (see
[flightgear-adapter.md](flightgear-adapter.md)). Neither shows that the numbers match a real
aircraft.
