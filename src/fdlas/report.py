"""Plain-text reports for pilots, in aviation units (kt, ft, ft/min) next to the SI values."""

from __future__ import annotations

from .telemetry import M_TO_FT, MPS_TO_KT

FPM = 60.0 * M_TO_FT


def _v(ev, key):
    m = ev["metrics"].get(key)
    return m.get("value") if isinstance(m, dict) else None


def _fmt(v, scale=1.0, nd=0, unit=""):
    if v is None:
        return "n/a"
    return f"{v * scale:.{nd}f}{unit}"


def event_lines(ev: dict, ranks: dict | None = None) -> list[str]:
    k = ev["type"]
    t = f"t={ev['t_start']:.1f}s"
    lines = []
    if k == "takeoff":
        lines.append(f"TAKEOFF {t}" + ("  (touch-and-go)" if "touch_and_go" in ev["flags"] else ""))
        lines.append(f"  roll {_fmt(_v(ev, 'roll_distance_m'), M_TO_FT, 0, ' ft')} in {_fmt(_v(ev, 'roll_time_s'), 1, 1, ' s')}"
                     f", rotate {_fmt(_v(ev, 'rotation_ias_mps'), MPS_TO_KT, 0, ' KIAS')}"
                     f", lift-off {_fmt(_v(ev, 'liftoff_ias_mps'), MPS_TO_KT, 0, ' KIAS')}"
                     f" at {_fmt(_v(ev, 'liftoff_pitch_deg'), 1, 1, ' deg')} pitch")
        lines.append(f"  roll roughness {_fmt(_v(ev, 'roll_vertical_std_g'), 1, 3, ' g')} vertical,"
                     f" {_fmt(_v(ev, 'roll_lateral_rms_g'), 1, 3, ' g')} lateral;"
                     f" heading wander {_fmt(_v(ev, 'roll_heading_spread_deg'), 1, 1, ' deg')}")
    elif k == "landing":
        lines.append(f"LANDING {t}" + ("  BOUNCED x%d" % _v(ev, "bounce_count") if _v(ev, "bounce_count") else ""))
        lines.append(f"  touchdown {_fmt(_v(ev, 'touchdown_ias_mps'), MPS_TO_KT, 0, ' KIAS')},"
                     f" sink {_fmt(_v(ev, 'sink_rate_mps'), FPM, 0, ' ft/min')},"
                     f" pitch {_fmt(_v(ev, 'touchdown_pitch_deg'), 1, 1, ' deg')},"
                     f" bank {_fmt(_v(ev, 'touchdown_roll_deg'), 1, 1, ' deg')}")
        lines.append(f"  peak normal {_fmt(_v(ev, 'peak_nz_g'), 1, 2, ' g')},"
                     f" peak side {_fmt(_v(ev, 'peak_abs_ny_g'), 1, 2, ' g')}"
                     + (", NOSE WHEEL FIRST" if "nose_first" in ev["flags"] else
                        ", nose and mains together" if "nose_with_mains_same_sample" in ev["flags"] else
                        f", nose down {_fmt(_v(ev, 'nose_gear_delay_s'), 1, 1, ' s')} after mains"))
        lines.append(f"  rollout {_fmt(_v(ev, 'rollout_distance_m'), M_TO_FT, 0, ' ft')},"
                     f" mean decel {_fmt(_v(ev, 'rollout_mean_decel_g'), 1, 2, ' g')},"
                     f" heading wander {_fmt(_v(ev, 'rollout_heading_spread_deg'), 1, 1, ' deg')}")
        osc = [f for f in ("pitch_oscillation", "roll_oscillation") if f in ev["flags"]]
        if osc:
            lines.append("  " + ", ".join(o.replace("_", " ") for o in osc) + " after touchdown")
    elif k == "taxi":
        lines.append(f"TAXI {t}: {_fmt(_v(ev, 'duration_s'), 1, 0, ' s')},"
                     f" up to {_fmt(_v(ev, 'max_gs_mps'), MPS_TO_KT, 0, ' kt')},"
                     f" roughness {_fmt(_v(ev, 'vertical_std_g'), 1, 3, ' g')}")
    elif k == "data_quality":
        lines.append(f"DATA QUALITY: {', '.join(ev['flags'])}")
    for metric, r in (ranks or {}).items():
        lines.append(f"  vs your others: {metric} rougher than {r['rougher_than']} of {r['compared_with']}")
    other = [f for f in ev["flags"] if f not in ("touch_and_go", "bounced", "nose_first", "pitch_oscillation",
                                                  "roll_oscillation", "simulated_data",
                                                  "nose_with_mains_same_sample")]
    if other and k != "data_quality":
        lines.append("  notes: " + ", ".join(other))
    return lines


def text_report(events: list[dict], ranks: list[dict] | None = None, header: str = "") -> str:
    out = [header] if header else []
    for i, ev in enumerate(events):
        out += event_lines(ev, ranks[i] if ranks else None)
    out.append("")
    out.append("Severity is shown as measured numbers and compared only with your own earlier events.")
    out.append("No hard-landing limit is applied: none has been validated for this aircraft or data source.")
    if any("simulated_data" in e["flags"] for e in events):
        out.append("Source: FlightGear simulation, not a measurement of a real aircraft.")
    return "\n".join(out)
