"""Innovations exist only for actual measurements in a phase."""

from __future__ import annotations

import csv
import sys
import xml.etree.ElementTree as ET
from math import sqrt
from pathlib import Path

import pytest

sys.path.insert(
    0, str(Path(__file__).resolve().parents[2] / "examples/state-estimation")
)
from innovation_dashboard import diagnostic, run, summarize
from position_fix_replay import Fix, Prediction, R


def test_innovation_uses_observation_and_prior_not_truth() -> None:
    prior = Prediction(2, 0.25)
    one = diagnostic(24, Fix(5, 3), prior, 10)
    other = diagnostic(25, Fix(5.2, 3), prior, -20)
    assert (one.phase, other.phase) == (0, 1)
    assert one.innovation == other.innovation == 1
    assert one.standardized == pytest.approx(1 / sqrt(0.25 + R))
    assert (one.error, other.error) == (-8, 22)
    missing = diagnostic(26, Fix(5.4, None), prior, 1)
    assert missing.innovation is missing.standardized is None
    assert summarize([other, missing])[:2] == (2, 1)


def test_gap_counts_and_rendered_dots(tmp_path: Path) -> None:
    run(tmp_path, seed=731, trials=2)
    with (tmp_path / "phase-diagnostics.csv").open(encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 18
    actual = {
        row["phase"]: int(row["innovation_count"])
        for row in rows
        if row["mode"] == "gaps" and row["model"] == "CWCV"
    }
    assert actual == {"Driven stage": 50, "Free spring": 26, "Damped return": 28}
    for kind, measurements in (("regular", 75), ("gaps", 52)):
        root = ET.parse(tmp_path / f"bench-innovation-{kind}.svg").getroot()
        dots = list(root.iter("{http://www.w3.org/2000/svg}circle"))
        assert len(dots) == 2 * 3 * measurements + 3  # two panels, three models, legend
