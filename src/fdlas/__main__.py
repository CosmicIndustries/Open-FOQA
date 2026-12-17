"""Command line: ``python -m fdlas analyze RUN.jsonl [--history DIR] [--json OUT]``
and ``python -m fdlas validate RUN.jsonl``.

Runs and the history folder are read only from the FDLAS data folder (``telemetry.data_dir``):
``$FDLAS_DATA_DIR``, else ``$FG_HOME/Export/fdlas``, else ``~/.fgfs/Export/fdlas``. A bare file
name is looked up there."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .compare import rank
from .events import ALGORITHM, DetectorConfig, detect
from .report import text_report
from .telemetry import (TelemetryError, channels_from_records, data_dir, load_jsonl, resolve_in_data_dir,
                        split_at_clock_steps, validate_records)


def analyze_file(path, cfg=None):
    records = load_jsonl(path)
    ch = channels_from_records(records)
    events = []
    for part in split_at_clock_steps(ch):
        events.extend(detect(part, cfg))
    return ch, events


def _history(paths, skip):
    hist = []
    for p in paths:
        if p.resolve() == skip.resolve():
            continue
        try:
            hist.extend(analyze_file(p)[1])
        except TelemetryError as e:
            print(f"note: skipping {p}: {e}", file=sys.stderr)
    return hist


def main(argv=None):
    ap = argparse.ArgumentParser(prog="fdlas", description="FDLAS event analysis",
                                 epilog=f"Reads runs only from the FDLAS data folder, now {data_dir()}.")
    ap.add_argument("--version", action="version", version=f"fdlas {__version__}")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("analyze", help="find takeoffs, landings, bounces, rollouts and taxi stretches")
    a.add_argument("run", type=Path, help="a run in the FDLAS data folder (a bare name is looked up there)")
    a.add_argument("--history", type=Path, help="folder of earlier .jsonl runs to compare against, inside the data folder")
    a.add_argument("--json", type=Path, help="write the events and comparisons here")
    v = sub.add_parser("validate", help="check records against the v0.1 schema")
    v.add_argument("run", type=Path, help="a run in the FDLAS data folder")
    args = ap.parse_args(argv)

    try:
        args.run = resolve_in_data_dir(args.run)
        if args.cmd == "analyze" and args.history:
            args.history = resolve_in_data_dir(args.history)
        if args.cmd == "validate":
            errs = validate_records(load_jsonl(args.run))
            print("\n".join(errs) if errs else f"{args.run}: all records valid")
            return 1 if errs else 0
        ch, events = analyze_file(args.run)
    except (TelemetryError, OSError) as e:
        print(f"fdlas: {e}", file=sys.stderr)
        return 2
    hist = (_history(sorted(list(args.history.glob("*.jsonl")) + list(args.history.glob("*.jsonl.gz"))), args.run)
            if args.history else [])
    ranks = [rank(e, hist) for e in events]
    head = (f"FDLAS {__version__}  {args.run.name}  source={ch.source_type}  aircraft="
            f"{ch.aircraft.get('model', '?')}  time={ch.time_basis}  samples={ch.n}")
    print(text_report(events, ranks, head))
    if args.json:
        args.json.write_text(json.dumps({
            "fdlas_version": __version__, "algorithm": ALGORITHM, "config": DetectorConfig().as_dict(),
            "run": str(args.run), "source": {"type": ch.source_type, "id": ch.source_id},
            "aircraft": ch.aircraft, "time_basis": ch.time_basis, "timing_issues": ch.issues,
            "events": [dict(e, compared_with_history=r) for e, r in zip(events, ranks)],
        }, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
