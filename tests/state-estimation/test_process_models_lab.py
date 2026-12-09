"""Check the closed forms against independently integrated kick responses."""

from __future__ import annotations

import sys
from math import cos, exp, fsum, pi, sin
from pathlib import Path

import pytest

sys.path.insert(
    0, str(Path(__file__).resolve().parents[2] / "examples/state-estimation")
)
from process_models_lab import (
    damped_mean,
    damper,
    driven,
    fixed_drive_error,
    render,
    spring,
)
from wiener_lab import process_covariance


@pytest.mark.parametrize("kind", ["damper", "spring"])
@pytest.mark.parametrize("rate", [0.0001, 0.099, 1.0, 2.0])
def test_against_simpson(kind: str, rate: float) -> None:
    t, q, steps = 1.7, 0.6, 1000
    terms = [[], [], []]
    for i in range(steps + 1):
        s = i * t / steps
        if kind == "damper":
            a, b = (1 - exp(-rate * s)) / rate, exp(-rate * s)
        else:
            a, b = sin(rate * s) / rate, cos(rate * s)
        weight = 1 if i in (0, steps) else 4 if i % 2 else 2
        for target, value in zip(terms, (a * a, a * b, b * b), strict=True):
            target.append(weight * value)
    expected = tuple(q * t / (3 * steps) * fsum(col) for col in terms)
    model = damper if kind == "damper" else spring
    assert model(t, rate, q) == pytest.approx(expected, rel=2e-8, abs=2e-8)


def test_reference_and_limits() -> None:
    assert spring(pi, 1, 1) == pytest.approx((pi / 2, 0, pi / 2))
    for model in (spring, damper):
        assert model(1.4, 0, 0.7) == driven(1.4, 0.7)
        assert model(1.4, 1e-11, 0.7) == pytest.approx(driven(1.4, 0.7))
        assert model(0, 1, 1) == (0, 0, 0)
    assert damper(100, 1, 1)[2] == pytest.approx(0.5)
    assert damped_mean(1, 0, 0, 0, 2) == (1, 2)
    assert damped_mean(1, 1, 0, 0, 2) == pytest.approx(
        (2 / exp(1), 2 * (1 - 1 / exp(1)))
    )
    assert damped_mean(1, 1, 0, 0, 0) == (0, 0)


def test_equal_variance_different_time_scaling() -> None:
    assert (
        driven(1, 1)[2]
        == fixed_drive_error(1, 1)[2]
        == process_covariance(3, 1, 3, held=False)[1][1]
        == 1
    )
    assert driven(2, 1)[2] == 2
    assert fixed_drive_error(2, 1)[2] == 4
    assert process_covariance(3, 2, 3, held=False)[1][1] == 8


def test_plot_output(tmp_path: Path) -> None:
    render(tmp_path)
    assert {p.name for p in tmp_path.iterdir()} == {
        "process-model-variance.svg",
        "process-forcing-variance.svg",
    }
