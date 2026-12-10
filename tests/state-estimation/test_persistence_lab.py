"""Check the exact bench calculation against an independent kernel integral."""

from __future__ import annotations

import csv
import sys
import xml.etree.ElementTree as ET
from math import fsum
from pathlib import Path

import pytest

sys.path.insert(
    0, str(Path(__file__).resolve().parents[2] / "examples/state-estimation")
)
from persistence_lab import position_variance, run


@pytest.mark.parametrize(("duration", "gain"), [(0.4, 0.5), (1.0, 0.0), (2.0, -2.0)])
def test_position_variance_matches_quadrature(duration: float, gain: float) -> None:
    count = 1000
    step = duration / count
    integral = step * fsum(
        (gain * (duration - (k + 0.5) * step) ** 2 / 2) ** 2 for k in range(count)
    )
    assert position_variance(duration, 0.7, gain) == pytest.approx(
        0.7 * integral, rel=1e-5
    )


def test_exports_match_crossover_and_limits(tmp_path: Path) -> None:
    run(tmp_path)
    with (tmp_path / "same-state-different-noise.csv").open(
        encoding="utf-8", newline=""
    ) as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 41
    assert [float(rows[i]["coefficient_var_m2"]) for i in (0, 10, 20, 40)] == [
        0.0,
        0.0125,
        0.05,
        0.2,
    ]
    assert {float(row["acceleration_var_m2"]) for row in rows} == {0.05}
    root = ET.parse(tmp_path / "same-state-different-noise.svg").getroot()
    assert root.tag == "{http://www.w3.org/2000/svg}svg"
