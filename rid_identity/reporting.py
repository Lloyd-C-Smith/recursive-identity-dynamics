"""Load complete measurements and render a portable, offline experiment report."""
from __future__ import annotations

import csv
import json
from importlib.resources import files
from typing import TextIO

from .experiment import Experiment, _check_number


def from_csv(stream: TextIO, *, max_cells: int = 100_000) -> Experiment:
    """Read history,probe,depth,response in any row order. Preserve text values."""
    _check_number(max_cells, "max_cells", 1)
    reader = csv.reader(stream, strict=True)
    if next(reader, None) != ["history", "probe", "depth", "response"]:
        raise ValueError("expected CSV header history,probe,depth,response")
    histories, depths, cells = {}, {}, {}
    for row in reader:
        if len(row) != 4 or any(not cell.strip() for cell in row):
            raise ValueError(f"line {reader.line_num} requires four nonblank fields")
        history, probe, depth, value = row
        if not depth.isascii() or not depth.isdecimal():
            raise ValueError(f"line {reader.line_num} needs a nonnegative integer depth")
        d = int(depth)
        if depths.setdefault(probe, d) != d:
            raise ValueError(f"line {reader.line_num} changes the depth of a probe")
        histories[history] = None
        if (history, probe) in cells:
            raise ValueError(f"line {reader.line_num} duplicates a measurement")
        if len(histories) * len(depths) > max_cells:
            raise ValueError("experiment exceeds max_cells")
        cells[history, probe] = value
    if not cells or len(cells) != len(histories) * len(depths):
        raise ValueError("provide a complete grid with one reading per history and probe")
    return Experiment.measure(histories, depths, lambda h, p: cells[h, p],
                              depth=depths.get, max_cells=max_cells)


def _display(value):
    if isinstance(value, str):
        return value
    if isinstance(value, tuple):
        return " · ".join(map(str, value)) or "Start"
    return str(value)


def report_data(experiment: Experiment, *, name="Experiment", description="",
                unit="Depth", note="", probe_label=_display, reading_label=_display) -> dict:
    """Serialisable display data. Assign equality codes in Python before rendering."""
    def labels(values, fmt):
        rendered = [str(fmt(v)) for v in values]
        if len(set(rendered)) != len(values):
            # Mixed types can print identically. Preserve distinguishability.
            return [f"{i + 1} / {s}" for i, s in enumerate(rendered)]
        return rendered

    unique = dict.fromkeys(v for row in experiment.rows for v in row)
    names = dict(zip(unique, labels(unique, reading_label)))
    return dict(name=name, description=description, unit=unit, note=note,
                histories=labels(experiment.histories, _display),
                probes=labels(experiment.probes, probe_label),
                depths=experiment.depths,
                rows=[[names[value] for value in row] for row in experiment.rows],
                curve=experiment.curve)


def html_report(*reports: dict) -> str:
    """Render report_data() results with no network or external dependencies."""
    if not reports:
        raise ValueError("supply at least one report")
    if any(d > 2**53 - 1 for report in reports for d in report["depths"]):
        raise ValueError("HTML depth exceeds the exact JavaScript integer range")
    encoded = json.dumps(reports, ensure_ascii=True, allow_nan=False)
    encoded = encoded.replace("<", r"\u003c").replace(">", r"\u003e").replace("&", r"\u0026")
    template = files("rid_identity").joinpath("report.html").read_text(encoding="utf-8")
    return template.replace("__RID_DATA__", encoded)
