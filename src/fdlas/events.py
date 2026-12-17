"""Takeoff, touchdown, bounce, rollout and taxi analysis.

Input is a :class:`fdlas.telemetry.Channels`; output is a list of event dicts::

    {"type": "landing", "t_start": 812.4, "t_end": 841.0, "i_start": ..., "i_end": ...,
     "metrics": {"peak_nz_g": {"value": 1.31, "unit": "g"}, ...},
     "flags": ["nose_first"], "confidence": "high",
     "algorithm": {"name": "fdlas.events", "version": "0.1.0"}}

The settings in :class:`DetectorConfig` only decide where an event starts and ends (when an
airborne stretch is a flight, how long after touchdown a lift-off counts as a bounce, ...).
None of them grades severity. Severity is reported as raw numbers and, in
:mod:`fdlas.compare`, against the pilot's own earlier events. There is deliberately no
"hard landing" limit: none has been validated for any aircraft, sensor or mounting.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass

from .telemetry import G0, Channels

ALGORITHM = {"name": "fdlas.events", "version": "0.1.0"}
KT = 0.514444


@dataclass
class DetectorConfig:
    min_airborne_s: float = 5.0          # an airborne stretch this long is a flight
    bounce_window_s: float = 6.0         # lift-off this soon after touchdown = bounce
    roll_start_gs_mps: float = 3 * KT    # takeoff roll starts where speed was last below this
    takeoff_throttle: float = 0.6        # ... or throttle was last below this
    rollout_end_gs_mps: float = 10 * KT  # landing rollout ends below this speed
    taxi_min_gs_mps: float = 2 * KT
    taxi_max_gs_mps: float = 30 * KT
    taxi_min_s: float = 3.0
    touchdown_pre_s: float = 0.5         # window for touchdown peaks
    touchdown_post_s: float = 1.5
    sink_window_s: float = 0.5           # sink rate = mean descent rate over this before touchdown
    rotation_pitch_rise_deg: float = 2.0  # rotation without nose-gear data: pitch up this much
    oscillation_window_s: float = 4.0
    oscillation_q_dps: float = 3.0       # pitch-rate swing that counts toward porpoising
    oscillation_p_dps: float = 5.0       # roll-rate swing that counts toward wing rocking
    settle_nz_band_g: float = 0.10       # "settled" = |nz - 1| and |q| inside these ...
    settle_q_dps: float = 2.0
    settle_hold_s: float = 1.0           # ... for this long

    def as_dict(self):
        return asdict(self)


# ------------------------------------------------------------------ helpers

def _m(value, unit):
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return {"value": None, "unit": unit}
    return {"value": round(value, 4) if isinstance(value, float) else value, "unit": unit}


def _vals(seq, i0, i1):
    return [v for v in seq[i0:i1] if v is not None]


def _rms(vals, center=0.0):
    return math.sqrt(sum((v - center) ** 2 for v in vals) / len(vals)) if vals else None


def _std(vals):
    if len(vals) < 2:
        return None
    m = sum(vals) / len(vals)
    return math.sqrt(sum((v - m) ** 2 for v in vals) / (len(vals) - 1))


def _peak_abs(vals):
    return max((abs(v) for v in vals), default=None)


def _integrate(t, v, i0, i1):
    """Trapezoid integral of v over samples i0..i1 (inclusive end index i1)."""
    s = 0.0
    for i in range(i0, min(i1, len(t) - 1)):
        a, b = v[i], v[i + 1]
        if a is None or b is None or t[i + 1] <= t[i]:
            continue
        s += 0.5 * (a + b) * (t[i + 1] - t[i])
    return s


def _index_at(t, time, lo=0):
    """First index at or after ``time``."""
    for i in range(lo, len(t)):
        if t[i] >= time:
            return i
    return len(t) - 1


def _unwrap_deg(vals):
    out = []
    prev = None
    off = 0.0
    for v in vals:
        if prev is not None:
            d = v - prev
            if d > 180:
                off -= 360
            elif d < -180:
                off += 360
        out.append(v + off)
        prev = v
    return out


def _swings(vals, threshold):
    """Number of alternating-sign excursions beyond +/- threshold (porpoise / wing-rock count)."""
    n = 0
    last = 0
    for v in vals:
        s = 1 if v > threshold else (-1 if v < -threshold else 0)
        if s and s != last:
            if last:
                n += 1
            last = s
    return n


def runs(contact):
    """Contiguous runs of the contact series: [(state, i0, i1_exclusive)]. Unknown values
    (None) inherit the previous known state."""
    out = []
    state = None
    start = 0
    for i, c in enumerate(contact):
        c = state if c is None else c
        if c is None:
            continue
        if state is None:
            state, start = c, i
        elif c != state:
            out.append((state, start, i))
            state, start = c, i
    if state is not None:
        out.append((state, start, len(contact)))
    return out


def _event(kind, ch, i0, i1, metrics, flags, confidence):
    i1 = min(i1, ch.n - 1)
    return {"type": kind, "t_start": ch.t[i0], "t_end": ch.t[i1], "i_start": i0, "i_end": i1,
            "metrics": metrics, "flags": flags, "confidence": confidence, "algorithm": dict(ALGORITHM)}


def _confidence(ch, need):
    missing = [name for name, seq in need.items() if not any(v is not None for v in seq)]
    return ("high" if not missing else "medium" if len(missing) <= 1 else "low"), missing


# ------------------------------------------------------------------ detector

def detect(ch: Channels, cfg: DetectorConfig | None = None) -> list[dict]:
    """All events in one continuous recording (split at clock resets first)."""
    cfg = cfg or DetectorConfig()
    contact = ch.contact()
    if not any(c is not None for c in contact):
        return [_event("data_quality", ch, 0, ch.n - 1, {}, ["no_ground_contact_data"], "low")]
    t = ch.t
    nz, nx, ny = ch.nz_g(), ch.nx_g(), ch.ny_g()
    q_dps = [math.degrees(r[1]) if r else None for r in ch.rate]
    p_dps = [math.degrees(r[0]) if r else None for r in ch.rate]
    r_dps = [math.degrees(r[2]) if r else None for r in ch.rate]
    pitch = [math.degrees(a[1]) if a else None for a in ch.att]
    roll = [math.degrees(a[0]) if a else None for a in ch.att]
    yaw = [math.degrees(a[2]) if a else None for a in ch.att]

    dts = sorted(b - a for a, b in zip(t, t[1:]) if b > a)
    dt_med = dts[len(dts) // 2] if dts else None
    base_flags = []
    if dt_med is not None and dt_med > 0.05:
        base_flags.append("low_sample_rate_peaks_may_be_missed")
    if any(c is None for c in contact):
        base_flags.append("contact_gaps_filled_from_previous_state")
    if ch.source_type == "flightgear":
        base_flags.append("simulated_data")

    rs = runs(contact)
    flights = [(i0, i1) for (s, i0, i1) in rs if not s and t[min(i1, ch.n - 1)] - t[i0] >= cfg.min_airborne_s]
    events = []
    used = []   # index ranges claimed by takeoff rolls and rollouts (excluded from taxi)
    prev_td = None

    for k, (lo, hi) in enumerate(flights):
        # ---------------- takeoff (only if the recording saw the ground before lift-off)
        if lo > 0:
            events.append(_takeoff(ch, cfg, lo, prev_td, contact, nz, ny, q_dps, r_dps, pitch, yaw,
                                   base_flags, dt_med))
            used.append((events[-1]["i_start"], lo))
        # ---------------- landing
        if hi < ch.n:
            next_lo = flights[k + 1][0] if k + 1 < len(flights) else ch.n
            ev = _landing(ch, cfg, hi, next_lo, rs, contact, nz, nx, ny, q_dps, p_dps, r_dps,
                          pitch, roll, yaw, base_flags, dt_med)
            events.append(ev)
            used.append((hi, ev["i_end"]))
            prev_td = hi

    events.extend(_taxi(ch, cfg, rs, used, nz, ny, base_flags))
    events.sort(key=lambda e: (e["t_start"], e["type"]))
    if ch.issues:
        events.append(_event("data_quality", ch, 0, ch.n - 1,
                             {"timing_issues": _m(len(ch.issues), "count")},
                             sorted({i["type"] for i in ch.issues}), "high"))
    return events


def _takeoff(ch, cfg, lo, prev_td, contact, nz, ny, q_dps, r_dps, pitch, yaw, base_flags, dt_med):
    t, gs = ch.t, ch.gs_mps
    floor = prev_td if prev_td is not None else 0
    i = lo - 1
    skips = 0
    while i > floor:
        g = gs[i]
        th = ch.throttle[i]
        if contact[i] is False:          # short hop during the roll
            if contact[i + 1] is not False:
                skips += 1
            i -= 1
            continue
        if g is None or g <= cfg.roll_start_gs_mps or (th is not None and th < cfg.takeoff_throttle):
            break
        i -= 1
    start = i + 1 if i + 1 < lo else i
    # a standing start: the throttle was already up while the wheels began to turn
    while start - 1 > floor and contact[start - 1] and gs[start - 1] is not None and gs[start - 1] > 0.05 \
            and (ch.throttle[start - 1] is None or ch.throttle[start - 1] >= cfg.takeoff_throttle):
        start -= 1
    between = _vals(gs, floor, lo) if prev_td is not None else []
    touch_and_go = bool(between) and min(between) > cfg.rollout_end_gs_mps
    flags = list(base_flags)
    if touch_and_go:
        flags.append("touch_and_go")
    if skips:
        flags.append("skipped_before_liftoff")

    # rotation: nose wheel leaves the ground while the mains are loaded
    rot = None
    method = None
    if any(v is not None for v in ch.gear_nose[start:lo]):
        for j in range(start, lo):
            if ch.gear_nose[j] is False and ch.gear_main[j]:
                rot, method = j, "nose_gear_unloaded"
                break
    if rot is None:
        base = _vals(pitch, start, max(start + 1, start + (lo - start) // 2))
        if base:
            p0 = sorted(base)[len(base) // 2]
            for j in range(start, lo):
                if pitch[j] is not None and pitch[j] - p0 >= cfg.rotation_pitch_rise_deg:
                    rot, method = j, "pitch_rise"
                    break
    i5 = _index_at(t, t[lo] + 5.0, lo)
    vs5 = _vals(ch.vs_mps, lo, i5 + 1)
    yaw_roll = _unwrap_deg(_vals(yaw, start, lo))
    nz_roll = _vals(nz, start, lo)
    m = {
        "roll_distance_m": _m(_integrate(t, gs, start, lo), "m"),
        "roll_time_s": _m(t[lo] - t[start], "s"),
        "rotation_ias_mps": _m(ch.ias_mps[rot] if rot is not None else None, "m/s"),
        "rotation_method": {"value": method, "unit": None},
        "liftoff_ias_mps": _m(ch.ias_mps[lo], "m/s"),
        "liftoff_gs_mps": _m(gs[lo], "m/s"),
        "liftoff_pitch_deg": _m(pitch[lo], "deg"),
        "rotation_peak_q_dps": _m(max(_vals(q_dps, rot if rot is not None else start, lo + 1), default=None), "deg/s"),
        "roll_vertical_std_g": _m(_std(nz_roll), "g"),
        "roll_lateral_rms_g": _m(_rms(_vals(ny, start, lo)), "g"),
        "roll_peak_abs_yaw_rate_dps": _m(_peak_abs(_vals(r_dps, start, lo)), "deg/s"),
        "roll_heading_spread_deg": _m(max(yaw_roll) - min(yaw_roll) if yaw_roll else None, "deg"),
        "initial_climb_mps": _m(sum(vs5) / len(vs5) if vs5 else None, "m/s"),
        "skips": _m(skips, "count"),
        "sample_interval_s": _m(dt_med, "s"),
    }
    conf, missing = _confidence(ch, {"ground_speed": gs[start:lo + 1], "specific_force": ch.sf[start:lo + 1],
                                    "attitude": ch.att[start:lo + 1], "airspeed": ch.ias_mps[start:lo + 1]})
    flags += [f"missing_{x}" for x in missing]
    return _event("takeoff", ch, start, lo, m, flags, conf)


def _landing(ch, cfg, td, next_lo, rs, contact, nz, nx, ny, q_dps, p_dps, r_dps, pitch, roll, yaw,
             base_flags, dt_med):
    t, gs = ch.t, ch.gs_mps
    flags = list(base_flags)
    # sink rate over the second before touchdown
    i_s = _index_at(t, t[td] - cfg.sink_window_s)
    vs = _vals(ch.vs_mps, i_s, td)
    sink = -sum(vs) / len(vs) if vs else None
    if sink is None:
        agl = [(t[i], ch.agl_m[i]) for i in range(i_s, td) if ch.agl_m[i] is not None]
        if len(agl) >= 2 and agl[-1][0] > agl[0][0]:
            sink = -(agl[-1][1] - agl[0][1]) / (agl[-1][0] - agl[0][0])
            flags.append("sink_rate_from_height_agl")
    w0 = _index_at(t, t[td] - cfg.touchdown_pre_s)
    w1 = _index_at(t, t[td] + cfg.touchdown_post_s, td) + 1
    nz_w = _vals(nz, w0, w1)

    # bounces: short airborne runs starting within the bounce window
    bounces = []
    last_contact = td
    for s, a, b in rs:
        if a <= td or s or a >= next_lo:
            continue
        if t[a] - t[td] > cfg.bounce_window_s:
            break
        dur = t[min(b, ch.n - 1)] - t[a]
        if dur >= cfg.min_airborne_s:
            break
        hmax = max(_vals(ch.agl_m, a, b), default=None)
        recontact = min(b, ch.n - 1)
        r0 = recontact
        r1 = _index_at(t, t[r0] + cfg.touchdown_post_s, r0) + 1
        bounces.append({"t": t[a], "airborne_s": round(dur, 3), "max_height_m": hmax,
                        "recontact_peak_nz_g": max(_vals(nz, r0, r1), default=None)})
        last_contact = recontact
    if bounces:
        flags.append("bounced")

    # which wheels touched first? (touchdown = first contact of any wheel)
    nose_delay = None
    main_delay = 0.0
    nose_td, main_td = ch.gear_nose[td], ch.gear_main[td]
    if nose_td is not None:
        if nose_td and not main_td:
            flags.append("nose_first")
            k = td
            while k < ch.n and ch.gear_main[k] is not True:
                k += 1
            main_delay = t[k] - t[td] if k < ch.n else None
            nose_delay = -main_delay if main_delay is not None else None
        elif nose_td and main_td:
            # both first loaded in the same sample: at this sample rate the order is unknown
            flags.append("nose_with_mains_same_sample")
            nose_delay = 0.0
        else:
            k = td
            while k < ch.n and ch.gear_nose[k] is not True:
                k += 1
            if k < ch.n:
                nose_delay = t[k] - t[td]

    # oscillation after the last re-contact
    o1 = _index_at(t, t[td] + cfg.oscillation_window_s, td) + 1
    porpoise = _swings(_vals(q_dps, td, o1), cfg.oscillation_q_dps)
    rocking = _swings(_vals(p_dps, td, o1), cfg.oscillation_p_dps)
    if porpoise >= 2:
        flags.append("pitch_oscillation")
    if rocking >= 2:
        flags.append("roll_oscillation")

    # settling: nz and pitch rate quiet for settle_hold_s
    settle = None
    run_start = None
    for i in range(last_contact, min(ch.n, next_lo)):
        a, q = nz[i], q_dps[i]
        quiet = a is not None and q is not None and abs(a - 1) <= cfg.settle_nz_band_g and abs(q) <= cfg.settle_q_dps
        if quiet:
            if run_start is None:
                run_start = i
            if t[i] - t[run_start] >= cfg.settle_hold_s:
                settle = t[run_start] - t[td]
                break
        else:
            run_start = None

    # rollout: from the last re-contact until the speed drops below rollout_end or the next takeoff
    end = last_contact
    while end < min(ch.n, next_lo) - 1 and (gs[end] is None or gs[end] > cfg.rollout_end_gs_mps):
        if contact[end] is False and t[end] - t[last_contact] > 0:
            break
        th = ch.throttle[end]
        if th is not None and th >= cfg.takeoff_throttle and t[end] - t[last_contact] > 0:
            break      # power up again: a touch-and-go, the rollout ends here
        end += 1
    dur = t[end] - t[last_contact]
    g0 = gs[last_contact]
    g1 = gs[end]
    yaw_r = _unwrap_deg(_vals(yaw, last_contact, end + 1))
    m = {
        "touchdown_ias_mps": _m(ch.ias_mps[td], "m/s"),
        "touchdown_gs_mps": _m(gs[td], "m/s"),
        "sink_rate_mps": _m(sink, "m/s"),
        "sink_rate_last_sample_mps": _m(-ch.vs_mps[td - 1] if td > 0 and ch.vs_mps[td - 1] is not None else None, "m/s"),
        "touchdown_pitch_deg": _m(pitch[td], "deg"),
        "touchdown_roll_deg": _m(roll[td], "deg"),
        "peak_nz_g": _m(max(nz_w, default=None), "g"),
        "peak_nz_minus_1g": _m(max(nz_w) - 1.0 if nz_w else None, "g"),
        "peak_abs_ny_g": _m(_peak_abs(_vals(ny, w0, w1)), "g"),
        "peak_abs_q_dps": _m(_peak_abs(_vals(q_dps, td, w1)), "deg/s"),
        "peak_abs_p_dps": _m(_peak_abs(_vals(p_dps, td, w1)), "deg/s"),
        "peak_abs_r_dps": _m(_peak_abs(_vals(r_dps, td, w1)), "deg/s"),
        "nose_gear_delay_s": _m(nose_delay, "s"),
        "main_gear_delay_s": _m(main_delay, "s"),
        "bounce_count": _m(len(bounces), "count"),
        "bounces": {"value": bounces, "unit": None},
        "pitch_oscillation_swings": _m(porpoise, "count"),
        "roll_oscillation_swings": _m(rocking, "count"),
        "settling_time_s": _m(settle, "s"),
        "rollout_distance_m": _m(_integrate(t, gs, last_contact, end), "m"),
        "rollout_time_s": _m(dur, "s"),
        "rollout_mean_decel_g": _m((g0 - g1) / dur / G0 if dur > 0 and g0 is not None and g1 is not None else None, "g"),
        "rollout_peak_decel_g": _m(-min(_vals(nx, last_contact, end + 1), default=0.0) if _vals(nx, last_contact, end + 1) else None, "g"),
        "rollout_lateral_rms_g": _m(_rms(_vals(ny, last_contact, end + 1)), "g"),
        "rollout_peak_abs_yaw_rate_dps": _m(_peak_abs(_vals(r_dps, last_contact, end + 1)), "deg/s"),
        "rollout_heading_spread_deg": _m(max(yaw_r) - min(yaw_r) if yaw_r else None, "deg"),
        "sample_interval_s": _m(dt_med, "s"),
    }
    if end >= min(ch.n, next_lo) - 1 and gs[end] is not None and gs[end] > cfg.rollout_end_gs_mps:
        flags.append("followed_by_takeoff" if next_lo < ch.n else "rollout_not_finished_in_recording")
    elif ch.throttle[end] is not None and ch.throttle[end] >= cfg.takeoff_throttle and next_lo < ch.n:
        flags.append("followed_by_takeoff")
    conf, missing = _confidence(ch, {"specific_force": ch.sf[w0:w1], "vertical_speed": ch.vs_mps[i_s:td + 1],
                                    "attitude": ch.att[td:w1], "ground_speed": gs[td:end + 1]})
    flags += [f"missing_{x}" for x in missing]
    return _event("landing", ch, td, end, m, flags, conf)


def _taxi(ch, cfg, rs, used, nz, ny, base_flags):
    t, gs = ch.t, ch.gs_mps
    blocked = [False] * ch.n
    for a, b in used:
        for i in range(max(a, 0), min(b + 1, ch.n)):
            blocked[i] = True
    out = []
    for s, a, b in rs:
        if not s:
            continue
        i = a
        while i < b:
            if blocked[i] or gs[i] is None or not (cfg.taxi_min_gs_mps <= gs[i] <= cfg.taxi_max_gs_mps):
                i += 1
                continue
            j = i
            while j < b and not blocked[j] and gs[j] is not None and cfg.taxi_min_gs_mps * 0.5 <= gs[j] <= cfg.taxi_max_gs_mps:
                j += 1
            if t[j - 1] - t[i] >= cfg.taxi_min_s:
                nzv = _vals(nz, i, j)
                m = {
                    "duration_s": _m(t[j - 1] - t[i], "s"),
                    "distance_m": _m(_integrate(t, gs, i, j - 1), "m"),
                    "max_gs_mps": _m(max(_vals(gs, i, j)), "m/s"),
                    "vertical_std_g": _m(_std(nzv), "g"),
                    "peak_abs_nz_minus_1g": _m(_peak_abs([v - 1 for v in nzv]), "g"),
                    "lateral_rms_g": _m(_rms(_vals(ny, i, j)), "g"),
                }
                conf, missing = _confidence(ch, {"specific_force": ch.sf[i:j]})
                out.append(_event("taxi", ch, i, j - 1, m, list(base_flags) + [f"missing_{x}" for x in missing], conf))
            i = j
    return out
