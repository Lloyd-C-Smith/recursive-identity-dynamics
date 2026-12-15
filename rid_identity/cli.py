"""Run a built-in study or inspect a table of measurements."""
from __future__ import annotations

import argparse
import csv
import json
from contextlib import nullcontext
from pathlib import Path
import sys

from . import studies
from .reporting import from_csv, html_report, report_data

STUDIES = ("cache", "network", "controller", "particles", "recovery", "spares", "retry")


def _hit(b):
    return "Hit" if b else "Miss"


def _case(name, *, edited=False):
    if name == "cache":
        table = studies.cache()
        reset = studies.cache(reset=True)
        edit = table.effects(reset, success=bool)
        return report_data(
            reset if edited else table, name="Cache", unit="New keys",
            description="Five keys fit. Every history ends in E. Insert new keys, then check which original keys still return a hit.",
            probe_label=lambda p: f"+{p[0]} / read {p[1]}", reading_label=_hit,
            note=f"Repeating ABCDE before each test removes all differences between histories. "
                 f"It costs {edit.lost} hits and restores {edit.gained}. The total stays the same.",
        )
    if name == "network":
        table = studies.network()
        match = [table.continuity(table, d).bijections for d, _ in table.curve]
        return report_data(
            studies.network(erase=True) if edited else table, name="Network", unit="Quiet ticks",
            description="Send two bits down a line of three relays. Read only the last relay as the signal travels.",
            probe_label=lambda p: f"Tick {len(p)}",
            note=f"Match the histories to a second copy by their readings alone. "
                 f"The number of possible pairings falls from {match[0]} to {match[1]} to {match[2]}.",
        )
    if name == "controller":
        table = studies.controller()

        def performance(t):
            result = t.decide(lambda h: h, score=int, policy=lambda h: h[0] ^ h[1])
            return f"{float(result.actual):.0%}"

        cue = table.decide(lambda h: h[1], score=int)
        return report_data(
            studies.controller(reversal=True) if edited else table, name="Controller", unit="Decision",
            description="Each history shows a calibration bit and a new cue. Try both switches. A hit means the chosen switch received the signal.",
            probe_label=lambda p: f"Switch {p}", reading_label=_hit,
            note=f"The best cue-only rule scores {float(cue.with_view):.0%}. Using the calibration scores "
                 f"{performance(table)} here and {performance(studies.controller(reversal=True))} when the wiring flips after calibration.",
        )
    if name == "particles":
        return report_data(
            studies.particles(), name="Particles", unit="Turn",
            description="Two histories reach the same local meeting. Redirect the outgoing particle once and count fresh contacts, up to three.",
            probe_label=lambda p: f"Turn {p}",
            note="Both unmodified trajectories turn right. A single change at tick 20 reveals which direction would have let each one receive more signals.",
        )
    if name == "recovery":
        return report_data(
            studies.recovery_times(), name="Recovery", unit="Deadline",
            description="After a missed contact, check whether three signals have arrived. Delay one encounter or interrupt one of two earlier recruitment events.",
            probe_label=lambda p: f"Tick {p[0]} / signal {p[1]}",
            reading_label=lambda x: "Received" if x else "Pending",
            note="After a delay, signal 8 arrives at tick 19. Interrupting either recruitment leaves only signal 4 accessible. Earlier deadlines remain part of the comparison.",
        )
    if name == "spares":
        return report_data(
            studies.spare_positions(omit=edited), name="Spares", unit="Tick",
            description="Two layouts contain the same 14 particles. Allow or prevent one "
                        "contact at tick 2. Can either layout reach input D9?",
            probe_label=lambda p: f"Tick {p[0]} / D{p[1]}",
            reading_label=lambda x: "Received" if x else "Unread",
            note=("Now Q reaches D9 at tick 53. P repeats without it." if edited else
                  "P reaches D9 at tick 173. Q repeats without it. Skipping the same early "
                  "contact in both layouts switches which one can ever reach D9."),
        )
    if name == "retry":
        return report_data(
            studies.retry_times(redirect=12 if edited else None), name="Retry", unit="Tick",
            description="Both pairs miss input D5 at tick 2. The signs of D1 and D7 are swapped between runs. "
                        "Which pair gets another chance at D5? Which receives more distinct inputs?",
            probe_label=lambda p: (f"Tick {p[0]} / D{p[1]}" if p[1] is not None
                                   else f"Tick {p[0]} / distinct inputs"),
            note=("Changing the trace left by D7 at tick 12 blocks the retry. "
                  "Both edited worlds repeat without reading D5." if edited else
                  "With D7 positive, the pair reads D5 at tick 23. It reaches three inputs in total, "
                  "including D0 at launch. With D7 negative, it reaches four. Neither run yields new inputs later."),
        )
    raise ValueError("unknown study")


def _study(name):
    report = _case(name)
    edits = {"cache": "Reset lookup order", "network": "Clear upstream relays",
             "controller": "Reverse the wiring", "retry": "Redirect the trace at tick 12",
             "spares": "Skip the contact at tick 2"}
    if name in edits:
        control = _case(name, edited=True)
        edit = dict(label=edits[name], rows=control["rows"], curve=control["curve"])
        if name in ("retry", "spares"):
            edit["note"] = control["note"]
        report["intervention"] = edit
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(prog="rid", description=__doc__)
    parser.add_argument("study", choices=STUDIES, nargs="?", help="default runs all seven")
    parser.add_argument("--csv", metavar="FILE", help="history,probe,depth,response or - for stdin")
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--json", action="store_true", help="print structured reports")
    output.add_argument("--html", type=Path, metavar="FILE", help="save an offline interactive report")
    args = parser.parse_args(argv)
    if args.study and args.csv is not None:
        parser.error("choose a study or --csv")
    try:
        if args.csv is not None:
            if args.csv != "-" and args.html and Path(args.csv).resolve() == args.html.resolve():
                parser.error("choose an output path different from the input CSV")
            stream = (nullcontext(sys.stdin) if args.csv == "-" else
                      open(args.csv, newline="", encoding="utf-8-sig"))
            with stream as source:
                reports = [report_data(from_csv(source), name="Measurements",
                           description="Each row is a separate history. Compare the measured responses as you include more probes.")]
        else:
            names = (args.study,) if args.study else STUDIES
            reports = [_study(name) for name in names]
            if args.html and not args.study:
                reports.reverse()
        if args.json:
            print(json.dumps(reports, indent=2, allow_nan=False))
        elif args.html:
            args.html.write_text(html_report(*reports), encoding="utf-8")
            print(f"Saved {args.html}")
        else:
            for report in reports:
                print(f"{report['name']}  /  {len(report['histories'])} histories, "
                      f"{len(report['probes'])} probes")
                print(report["description"])
                print(f"{report['unit']} → groups    " + "    ".join(
                    f"{d} → {count}" for d, count in report["curve"]))
                if report["note"]:
                    print(report["note"])
                print()
    except (OSError, csv.Error, ValueError) as error:
        parser.error(str(error))
