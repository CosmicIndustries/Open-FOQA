"""Load canonical FDLAS telemetry (JSON Lines) and turn it into time-ordered channels.

Each line of a ``.jsonl`` file is one record that follows ``schemas/telemetry-v0.1.schema.json``.
Nothing here changes a raw value: channels are copied out of the records, and every derived
channel (such as normal specific force in g) is computed separately and named as derived.

Time: event timing uses the source's own timeline when the record carries one
(``time.simulation_time_s`` for FlightGear, ``time.mission_elapsed_s`` or a monotonic
``time.source_timestamp_ns`` for a device). UTC ``timestamp_ns`` is used only when no source
time exists, and the channel set says which basis it used.
"""

from __future__ import annotations

import json
import math
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Iterator

G0 = 9.80665                 # standard gravity, m/s^2
MPS_TO_KT = 1.0 / 0.514444
M_TO_FT = 1.0 / 0.3048

SCHEMA_PATH = Path(__file__).resolve().parents[2] / "schemas" / "telemetry-v0.1.schema.json"


class TelemetryError(ValueError):
    """The input is not usable FDLAS telemetry."""


# ------------------------------------------------------------------ reading

DATA_DIR_ENV = "FDLAS_DATA_DIR"


def data_dir() -> Path:
    """The one folder the analyzer reads runs from.

    ``$FDLAS_DATA_DIR`` when set; otherwise the folder the FlightGear add-on writes to,
    ``$FG_HOME/Export/fdlas``, with ``FG_HOME`` defaulting to ``~/.fgfs`` as in fgfs-mga."""
    env = os.environ.get(DATA_DIR_ENV)
    if env:
        return Path(os.path.realpath(os.path.expanduser(env)))
    fg_home = os.environ.get("FG_HOME") or os.path.join(os.path.expanduser("~"), ".fgfs")
    return Path(os.path.realpath(os.path.join(fg_home, "Export", "fdlas")))


def _outside(path, base: str) -> TelemetryError:
    return TelemetryError(f"{path}: outside the FDLAS data folder {base} (the analyzer reads only "
                          f"from there; set {DATA_DIR_ENV} to use another folder)")


def resolve_in_data_dir(path: str | Path, root: str | Path | None = None) -> Path:
    """Return ``path`` as a real path inside the data folder, or raise ``TelemetryError``.

    A bare or relative name is looked up inside the folder. Absolute paths, ``..`` and symlinks
    are followed first, and the result must still be inside the folder."""
    base = os.path.realpath(str(root) if root is not None else str(data_dir()))
    full = os.path.realpath(os.path.join(base, os.path.expanduser(str(path))))
    if full != base and not full.startswith(base + os.sep):
        raise _outside(path, base)
    return Path(full)


def iter_jsonl(path: str | Path, root: str | Path | None = None) -> Iterator[dict]:
    """Yield records from a JSON Lines file (``.jsonl`` or ``.jsonl.gz``) inside the data folder
    (see ``data_dir``; ``root`` overrides it). A last line cut short (a recorder killed
    mid-write) is skipped; any other unreadable line is an error."""
    base = os.path.realpath(str(root) if root is not None else str(data_dir()))
    full = os.path.realpath(os.path.join(base, os.path.expanduser(str(path))))
    if not full.startswith(base + os.sep):
        raise _outside(path, base)
    if full.endswith(".gz"):
        import gzip
        with gzip.open(full, "rt", encoding="utf-8") as f:
            lines = f.read().splitlines()
    else:
        with open(full, encoding="utf-8") as f:
            lines = f.read().splitlines()
    for n, line in enumerate(lines, 1):
        line = line.strip()
        if not line:
            continue
        try:
            yield json.loads(line)
        except json.JSONDecodeError as e:
            if n == len(lines):
                return
            raise TelemetryError(f"{path}:{n}: not JSON ({e.msg})") from None


def load_jsonl(path: str | Path, root: str | Path | None = None) -> list[dict]:
    return list(iter_jsonl(path, root))


def schema_validator():
    """A jsonschema validator for the v0.1 schema, or None if jsonschema isn't installed."""
    try:
        from jsonschema import Draft202012Validator
    except ImportError:
        return None
    return Draft202012Validator(json.loads(SCHEMA_PATH.read_text(encoding="utf-8")))


def validate_records(records: Iterable[dict], limit: int = 20) -> list[str]:
    """Schema errors as readable lines (empty list = all valid). Needs jsonschema."""
    v = schema_validator()
    if v is None:
        raise TelemetryError("validation needs the jsonschema package (pip install jsonschema)")
    errors = []
    for i, rec in enumerate(records):
        for e in v.iter_errors(rec):
            where = "/".join(str(p) for p in e.absolute_path) or "(record)"
            errors.append(f"record {i}: {where}: {e.message}")
            if len(errors) >= limit:
                return errors
    return errors


# ------------------------------------------------------------------ channels

def _get(d, *path):
    for p in path:
        if not isinstance(d, dict) or p not in d:
            return None
        d = d[p]
    return d


def _f(v):
    if v is None or isinstance(v, bool):
        return None
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(v) else v


@dataclass
class Channels:
    """Time-ordered channels from one recording. Lists hold None where a record had no value."""

    t: list[float]
    time_basis: str
    source_type: str
    source_id: str
    aircraft: dict
    gs_mps: list
    ias_mps: list
    vs_mps: list
    agl_m: list
    alt_m: list
    on_ground: list            # True/False/None, from flight_state.on_ground
    gear_main: list            # True/False/None: any main/tail wheel loaded (flight_state.gear)
    gear_nose: list            # True/False/None: nose wheel loaded
    throttle: list
    sf: list                   # [x, y, z] specific force, m/s^2, body FRD, or None
    rate: list                 # [p, q, r] rad/s, body FRD, or None
    att: list                  # [roll, pitch, yaw] rad, or None
    flags: list                # quality flags per record
    issues: list = field(default_factory=list)   # data-quality findings for the whole run

    @property
    def n(self):
        return len(self.t)

    # derived channels (names say what they are)
    def nz_g(self):
        """Normal specific force in g with the sign flipped (+1 at rest). Derived from raw
        accelerometer Z; this is what a strapped-down accelerometer reads, not CG load."""
        return [(-s[2] / G0) if s else None for s in self.sf]

    def nx_g(self):
        return [(s[0] / G0) if s else None for s in self.sf]

    def ny_g(self):
        return [(s[1] / G0) if s else None for s in self.sf]

    def contact(self):
        """Ground contact: weight on any wheel (main, tail or nose), else on_ground. None where
        unknown. A nose-wheel-only contact counts: a wheelbarrowing aircraft is on the ground."""
        out = []
        for m, nz, o in zip(self.gear_main, self.gear_nose, self.on_ground):
            if m is None and nz is None:
                out.append(o)
            else:
                out.append(bool(m) or bool(nz))
        return out

    def slice(self, i0, i1):
        """Channels for records i0..i1-1 (issues are kept)."""
        kw = {}
        for name in self.__dataclass_fields__:
            v = getattr(self, name)
            kw[name] = v[i0:i1] if isinstance(v, list) and name != "issues" else v
        return Channels(**kw)


def _time_of(rec):
    sim = _f(_get(rec, "time", "simulation_time_s"))
    if sim is not None:
        return sim, "simulation"
    me = _f(_get(rec, "time", "mission_elapsed_s"))
    if me is not None:
        return me, "mission_elapsed"
    st = _get(rec, "time", "source_timestamp_ns")
    if isinstance(st, int) and _get(rec, "time", "timescale") in ("MONOTONIC", "SIMULATION", "MISSION_ELAPSED"):
        return st / 1e9, "source_" + _get(rec, "time", "timescale").lower()
    ts = rec.get("timestamp_ns")
    if isinstance(ts, int):
        return ts / 1e9, "utc"
    raise TelemetryError("record has no usable time")


def _vec(v):
    if isinstance(v, list) and len(v) == 3 and all(_f(x) is not None for x in v):
        return [float(x) for x in v]
    return None


def _gear(rec, roles):
    gear = _get(rec, "flight_state", "gear")
    if not isinstance(gear, list):
        return None
    vals = [g.get("wow") for g in gear if isinstance(g, dict) and g.get("role") in roles
            and isinstance(g.get("wow"), bool)]
    if not vals:
        return None
    return any(vals)


def channels_from_records(records: list[dict]) -> Channels:
    if not records:
        raise TelemetryError("no records")
    rows = []
    bases = set()
    for rec in records:
        if rec.get("schema_version") != "0.1":
            raise TelemetryError(f"unsupported schema_version {rec.get('schema_version')!r}")
        t, basis = _time_of(rec)
        bases.add(basis)
        rows.append((t, rec))
    if len(bases) > 1:
        raise TelemetryError(f"records mix time bases: {sorted(bases)}")
    basis = bases.pop()
    # Keep file order: a backwards step is a clock discontinuity, not something to sort away.
    first = records[0]
    fs = lambda r, k: _f(_get(r, "flight_state", k))
    ch = Channels(
        t=[t for t, _ in rows],
        time_basis=basis,
        source_type=_get(first, "source", "type") or "other",
        source_id=_get(first, "source", "id") or "",
        aircraft=first.get("aircraft") or {},
        gs_mps=[fs(r, "ground_speed_mps") for _, r in rows],
        ias_mps=[fs(r, "indicated_airspeed_mps") for _, r in rows],
        vs_mps=[fs(r, "vertical_speed_mps") for _, r in rows],
        agl_m=[fs(r, "height_agl_m") for _, r in rows],
        alt_m=[fs(r, "altitude_m") for _, r in rows],
        on_ground=[_get(r, "flight_state", "on_ground") if isinstance(_get(r, "flight_state", "on_ground"), bool) else None
                   for _, r in rows],
        gear_main=[_gear(r, ("main", "tail")) for _, r in rows],
        gear_nose=[_gear(r, ("nose",)) for _, r in rows],
        throttle=[_f(_get(r, "flight_state", "controls", "throttle_norm")) for _, r in rows],
        sf=[_vec(_get(r, "imu", "accelerometer", "specific_force_mps2")) for _, r in rows],
        rate=[_vec(_get(r, "imu", "gyroscope", "angular_rate_rad_s")) for _, r in rows],
        att=[_vec(_get(r, "derived", "attitude_euler_rad", "value")) for _, r in rows],
        flags=[list(_get(r, "quality", "flags") or []) for _, r in rows],
    )
    ch.issues = check_timing(ch.t)
    return ch


def check_timing(t: list[float]) -> list[dict]:
    """Gaps and clock steps. Returns findings; never edits the times."""
    issues = []
    if len(t) < 3:
        return issues
    d = sorted(b - a for a, b in zip(t, t[1:]) if b > a)
    if not d:
        return [{"type": "no_time_progress", "index": 0}]
    med = d[len(d) // 2]
    for i, (a, b) in enumerate(zip(t, t[1:]), 1):
        if b < a:
            issues.append({"type": "clock_step_back", "index": i, "t": b, "step_s": b - a})
        elif b == a:
            issues.append({"type": "duplicate_time", "index": i, "t": b})
        elif b - a > max(5 * med, 0.5):
            issues.append({"type": "gap", "index": i, "t": a, "gap_s": b - a})
    return issues


def split_at_clock_steps(ch: Channels) -> list[Channels]:
    """A FlightGear reset or a device reboot restarts the clock; analyse each run separately."""
    cuts = [i["index"] for i in ch.issues if i["type"] == "clock_step_back"]
    if not cuts:
        return [ch]
    out = []
    edges = [0] + cuts + [ch.n]
    for a, b in zip(edges, edges[1:]):
        if b - a >= 2:
            part = ch.slice(a, b)
            part.issues = check_timing(part.t)
            out.append(part)
    return out
