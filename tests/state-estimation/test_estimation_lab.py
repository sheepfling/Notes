"""Checks for the rendered estimation lab and its analytic reference values."""

from __future__ import annotations

import os
import subprocess
import sys
import xml.etree.ElementTree as ET
from math import exp, isclose
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
EXAMPLE = ROOT / "examples" / "state-estimation"
sys.path.insert(0, str(EXAMPLE))
from estimation_lab import (
    Curve,
    bias_update,
    draw_svg,
    gain_variance,
    offset_noise,
    posterior_particles,
    variance_comparison,
)


@pytest.mark.parametrize(
    "beta,noise", [(0.0, 0.0), (1.0, 0.5), (2.0, 0.25), (-1.5, 0.75)]
)
def test_conditional_moments(beta: float, noise: float) -> None:
    values = variance_comparison(beta, noise)
    assert values == pytest.approx(
        {
            "Exact moments": 3 + beta**2 + noise,
            "Full axis cubature": 2 + noise,
            "Conditional, two nodes": 1 + beta**2 + noise,
            "Frozen coefficient, Hermite": 3 + noise,
            "Conditional, Hermite": 3 + beta**2 + noise,
        }
    )


def test_bias_and_gain_analytic_answers() -> None:
    assert bias_update(23, 1) == pytest.approx((22, 0.5, -2 / 3))
    assert gain_variance(0.5) == 4 * gain_variance(1)
    with pytest.raises(ValueError, match="unidentifiable"):
        gain_variance(0)


def test_interval_composition_and_zero_time() -> None:
    assert isclose(offset_noise(3, 0), 0.12)
    assert offset_noise(0, 0.4) == 0
    assert isclose(
        offset_noise(3, 0.4),
        exp(-2 * 0.4 * 2) * offset_noise(1, 0.4) + offset_noise(2, 0.4),
    )
    assert isclose(offset_noise(3, 1e-12), offset_noise(3, 0), rel_tol=1e-10)


def test_particles_normalize_and_reject_zero_evidence() -> None:
    assert posterior_particles((2e-300, 8e-300)) == pytest.approx((0.2, 0.8))
    with pytest.raises(ValueError, match="zero evidence"):
        posterior_particles((0, 0))


def test_public_cli(tmp_path: Path) -> None:
    out = tmp_path / "example plots"
    run = subprocess.run(
        (
            sys.executable,
            os.fspath(EXAMPLE / "estimation_lab.py"),
            "--out",
            os.fspath(out),
            "--beta",
            "2",
            "--noise-variance",
            "0.25",
        ),
        check=True,
        capture_output=True,
        text=True,
    )
    assert "Exact moments: 7.25" in run.stdout
    assert "Conditional, Hermite: 7.25" in run.stdout
    assert {p.name for p in out.glob("*.svg")} == {
        "conditional-cubature.svg",
        "kalman-coupling.svg",
        "two-modes.svg",
        "calibration-spacing.svg",
        "interval-noise.svg",
    }
    for svg in out.glob("*.svg"):
        root = ET.parse(svg).getroot()
        assert root.tag == "{http://www.w3.org/2000/svg}svg"
        assert root.findall("{*}g/{*}polyline")


def test_all_negative_chart_shows_zero_and_contains_curve(tmp_path: Path) -> None:
    path = tmp_path / "negative.svg"
    draw_svg(
        path, "Example", "", "x", "y", [Curve("negative", "#123456", (0, 1), (-2, -1))]
    )
    ns = "{http://www.w3.org/2000/svg}"
    root = ET.parse(path).getroot()
    assert any(
        t.text == "0" and t.attrib.get("text-anchor") == "end"
        for t in root.iter(f"{ns}text")
    )
    points = next(root.iter(f"{ns}polyline")).attrib["points"].split()
    assert all(92 <= float(p.split(",")[1]) <= 316 for p in points)
