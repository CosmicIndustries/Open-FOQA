"""Deterministic synthetic circuits (taxi, takeoff, pattern, landing, rollout, taxi) as canonical
FDLAS records. Used as regression fixtures for the event detectors: the generator knows the
true roll distance, touchdown time, bounce and nose-first state, so tests can check the
detector against them. This is a kinematic script, not a flight model: do not read its numbers
as PA-28 performance.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

from .telemetry import G0

KT = 0.514444


@dataclass
class Scenario:
    dt: float = 0.02
    seed: int = 1
    taxi_rough_g: float = 0.03          # std of vertical bumps while taxiing
    roll_accel_mps2: float = 1.6
    rotate_mps: float = 55 * KT
    liftoff_mps: float = 58 * KT
    approach_mps: float = 65 * KT
    touchdown_mps: float = 52 * KT
    sink_at_touchdown_mps: float = 0.8
    touchdown_peak_g: float = 1.35
    bounce: bool = False
    bounce_airborne_s: float = 1.0
    nose_first: bool = False
    touch_and_go: bool = False
    rollout_decel_mps2: float = 1.5
    start_utc_ns: int = 1_797_465_000_000_000_000
    truth: dict = field(default_factory=dict)


class _Gen:
    def __init__(self, sc: Scenario):
        self.sc = sc
        self.rng = random.Random(sc.seed)
        self.t = 0.0
        self.rows = []
        self.gs = 0.0
        self.agl = 0.0
        self.vs = 0.0
        self.pitch = 0.0
        self.x = 0.0

    def emit(self, *, nz=1.0, nx=0.0, ny=0.0, main=True, nose=True, throttle=0.0, roll=0.0, p=0.0):
        self.rows.append(dict(t=self.t, gs=self.gs, agl=self.agl, vs=self.vs, pitch=self.pitch, nz=nz,
                              nx=nx, ny=ny, main=main, nose=nose, throttle=throttle, roll=roll, p=p,
                              x=self.x))
        self.t += self.sc.dt
        self.x += self.gs * self.sc.dt
        self.agl = max(0.0, self.agl + self.vs * self.sc.dt)

    def steps(self, seconds):
        return max(1, int(round(seconds / self.sc.dt)))


def generate(sc: Scenario | None = None) -> list[dict]:
    sc = sc or Scenario()
    g = _Gen(sc)
    dt = sc.dt
    truth = sc.truth

    def taxi(seconds, speed):
        g.gs = speed
        for _ in range(g.steps(seconds)):
            g.emit(nz=1.0 + g.rng.gauss(0, sc.taxi_rough_g), ny=g.rng.gauss(0, 0.01), throttle=0.2)

    def takeoff():
        start_t = g.t
        start_x = g.x
        g.vs = 0.0
        rotated = False
        while True:
            g.gs += sc.roll_accel_mps2 * dt
            if g.gs >= sc.rotate_mps and not rotated:
                rotated = True
                truth.setdefault("rotation_t", []).append(g.t)
            if rotated:
                g.pitch = min(8.0, g.pitch + 4.0 * dt)
            if g.gs >= sc.liftoff_mps:
                break
            g.emit(nz=1.0 + g.rng.gauss(0, 0.01), nx=sc.roll_accel_mps2 / G0, main=True,
                   nose=not rotated, throttle=1.0)
        truth.setdefault("liftoff_t", []).append(g.t)
        truth.setdefault("roll_start_t", []).append(start_t)
        truth.setdefault("roll_distance_m", []).append(g.x - start_x)

    def pattern():
        g.vs = 3.5
        for _ in range(g.steps(30)):
            g.emit(main=False, nose=False, throttle=1.0)
        g.vs = 0.0
        g.pitch = 2.0
        g.gs = sc.approach_mps
        for _ in range(g.steps(40)):
            g.emit(main=False, nose=False, throttle=0.6)
        # descend until 3 m, then flare to the touchdown sink rate
        g.vs = -3.0
        flare_h = 2.0 * (3.0 + sc.sink_at_touchdown_mps) / 2.0
        while g.agl > flare_h:
            g.emit(main=False, nose=False, throttle=0.2)
        n = g.steps(2.0)
        v0 = g.vs
        s0 = g.gs
        for k in range(n):
            f = (k + 1) / n
            g.vs = v0 + (-sc.sink_at_touchdown_mps - v0) * f
            g.gs = s0 + (sc.touchdown_mps - s0) * f
            g.pitch = 2.0 + 4.0 * f
            if sc.nose_first:
                g.pitch = 2.0 - 3.0 * f
            g.emit(main=False, nose=sc.nose_first and g.agl < 0.15, throttle=0.0)
            if g.agl <= 0.0:
                break
        while g.agl > 0.0:
            g.emit(main=False, nose=sc.nose_first and g.agl < 0.15, throttle=0.0)

    def pulse(peak, nose):
        width = 0.12
        n = g.steps(width)
        for k in range(n):
            a = math.sin(math.pi * (k + 0.5) / n)
            g.emit(nz=1.0 + (peak - 1.0) * a, nx=-0.05, main=True, nose=nose, throttle=0.0)

    def landing(go_again=False):
        truth.setdefault("touchdown_t", []).append(g.t)
        g.vs = 0.0
        g.agl = 0.0
        pulse(sc.touchdown_peak_g, sc.nose_first)
        if sc.bounce:
            for _ in range(g.steps(0.2)):
                g.emit(main=True, nose=sc.nose_first, throttle=0.0)
            g.vs = 1.0
            n = g.steps(sc.bounce_airborne_s)
            for k in range(n):
                g.vs = 1.0 - 2.0 * (k + 1) / n
                g.emit(nz=1.0, main=False, nose=False, throttle=0.0)
            g.agl = 0.0
            g.vs = 0.0
            pulse(1.0 + (sc.touchdown_peak_g - 1.0) * 0.6, sc.nose_first)
        # nose comes down 1.5 s after the mains
        nose_t = g.t + 1.5
        while g.gs > 4.0:
            g.gs = max(4.0, g.gs - sc.rollout_decel_mps2 * dt)
            g.pitch = max(0.0, g.pitch - 3.0 * dt)
            g.emit(nz=1.0 + g.rng.gauss(0, 0.01), nx=-sc.rollout_decel_mps2 / G0,
                   main=True, nose=sc.nose_first or g.t >= nose_t, throttle=0.0)
            if go_again and g.gs <= 40 * KT:
                truth["touch_and_go_at"] = g.t
                return

    taxi(20, 6.0)
    g.gs = 0.0
    for _ in range(g.steps(3)):
        g.emit(throttle=0.0)
    takeoff()
    pattern()
    landing(go_again=sc.touch_and_go)
    if sc.touch_and_go:
        g.pitch = 0.0
        takeoff()
        pattern()
        landing()
    taxi(15, 5.0)
    g.gs = 0.0
    for _ in range(g.steps(2)):
        g.emit(throttle=0.0)
    return _records(g, sc)


def _records(g: _Gen, sc: Scenario) -> list[dict]:
    out = []
    prev_pitch = None
    interval = int(round(sc.dt * 1e9))
    for r in g.rows:
        q = 0.0 if prev_pitch is None else math.radians(r["pitch"] - prev_pitch) / sc.dt
        prev_pitch = r["pitch"]
        out.append({
            "schema_version": "0.1",
            "timestamp_ns": sc.start_utc_ns + int(round(r["t"] * 1e9)),
            "source": {"type": "other", "id": f"synthetic-seed{sc.seed}", "adapter_version": "fdlas.synthetic 0.1.0"},
            "aircraft": {"model": "synthetic tricycle"},
            "flight_state": {
                "on_ground": r["main"] or r["nose"],
                "latitude_deg": 32.0,
                "longitude_deg": -83.0 + r["x"] / 94_000.0,
                "altitude_m": 90.0 + r["agl"],
                "height_agl_m": r["agl"],
                "ground_speed_mps": r["gs"],
                "indicated_airspeed_mps": r["gs"],
                "vertical_speed_mps": r["vs"],
                "gear": [{"index": 0, "role": "nose", "wow": r["nose"]},
                         {"index": 1, "role": "main", "wow": r["main"]},
                         {"index": 2, "role": "main", "wow": r["main"]}],
                "controls": {"throttle_norm": r["throttle"]},
            },
            "imu": {
                "frame": "body_frd",
                "accelerometer": {"specific_force_mps2": [r["nx"] * G0, r["ny"] * G0, -r["nz"] * G0]},
                "gyroscope": {"angular_rate_rad_s": [math.radians(r["p"]), q, 0.0]},
            },
            "derived": {"attitude_euler_rad": {"value": [math.radians(r["roll"]), math.radians(r["pitch"]),
                                                         math.radians(90.0)],
                                               "frame": "body_from_local_level_zyx", "method": "synthetic"}},
            "quality": {"valid": True, "flags": ["synthetic"], "sample_interval_ns": interval},
            "time": {"clock_id": f"synthetic-seed{sc.seed}", "clock_source": "imported", "timescale": "SIMULATION",
                     "source_timestamp_ns": int(round(r["t"] * 1e9)), "simulation_time_s": round(r["t"], 6),
                     "synchronization_state": "not_applicable", "mapping_method": "synthetic"},
        })
    return out
