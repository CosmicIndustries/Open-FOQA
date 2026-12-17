"""Compare an event with the pilot's own earlier events of the same type.

This is the only judgement FDLAS makes about severity, and it is relative: "firmer than 7 of
your 9 other landings", never "hard landing". An absolute limit needs aircraft-specific,
sensor-specific validation that FDLAS doesn't have.
"""

from __future__ import annotations

# metric -> True when a bigger number is the rougher / worse outcome
RANKED = {
    "landing": {
        "peak_nz_g": True,
        "sink_rate_mps": True,
        "peak_abs_ny_g": True,
        "bounce_count": True,
        "pitch_oscillation_swings": True,
        "rollout_heading_spread_deg": True,
    },
    "takeoff": {
        "roll_vertical_std_g": True,
        "roll_lateral_rms_g": True,
        "roll_heading_spread_deg": True,
        "skips": True,
    },
    "taxi": {
        "vertical_std_g": True,
        "peak_abs_nz_minus_1g": True,
    },
}


def _value(ev, metric):
    m = ev.get("metrics", {}).get(metric)
    v = m.get("value") if isinstance(m, dict) else None
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def rank(event: dict, history: list[dict]) -> dict:
    """For each ranked metric: how many earlier events of the same type were lower, equal and
    higher. Empty when there is no history of that type."""
    kind = event["type"]
    if kind not in RANKED:
        return {}
    same = [h for h in history if h.get("type") == kind and h is not event]
    out = {}
    for metric, bigger_is_rougher in RANKED[kind].items():
        v = _value(event, metric)
        others = [x for x in (_value(h, metric) for h in same) if x is not None]
        if v is None or not others:
            continue
        lower = sum(1 for x in others if x < v)
        higher = sum(1 for x in others if x > v)
        rougher_than = lower if bigger_is_rougher else higher
        out[metric] = {
            "value": v,
            "compared_with": len(others),
            "rougher_than": rougher_than,
            "smoother_than": higher if bigger_is_rougher else lower,
            "median_of_others": sorted(others)[len(others) // 2],
        }
    return out
