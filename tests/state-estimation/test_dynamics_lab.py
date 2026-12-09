"""Reference checks for drift, motor input and changing diffusion."""

from __future__ import annotations

import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

sys.path.insert(
    0, str(Path(__file__).resolve().parents[2] / "examples/state-estimation")
)
from dynamics_lab import diffusion_variances, orbit_disagreement, render
from wiener_lab import replay


def test_analytic_examples() -> None:
    assert orbit_disagreement(0.0) == 0
    assert orbit_disagreement(0.001) == pytest.approx(0.001**2 / 2, rel=1e-6)
    assert diffusion_variances(0.0) == (0, 0, 0)
    assert diffusion_variances(2.0) == pytest.approx((26 / 3, 4, 2))


def test_known_drive_leaves_zero_innovation_on_matching_reading() -> None:
    means, _ = replay(2, (0.0, 2.0), (0.0, 2.0), held=False, drive=(0.0, 1.0))
    assert means == (0, 2)


def test_render_dynamics(tmp_path: Path) -> None:
    render(tmp_path)
    paths = sorted(tmp_path.iterdir())
    assert [p.name for p in paths] == [
        "diffusion-scaling.svg",
        "known-input.svg",
        "orbit-drift.svg",
    ]
    assert all(
        ET.parse(p).getroot().tag == "{http://www.w3.org/2000/svg}svg" for p in paths
    )
