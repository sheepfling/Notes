"""Check the preference posterior independently of its derivation."""

from math import atan, cos, degrees, pi, sin, sqrt
from pathlib import Path
from xml.etree import ElementTree

import pytest


def test_lottery_choice_and_later_prediction() -> None:
    n = 100_000
    retained = 0
    choose_zero_later = 0
    for idx in range(n):
        angle = (idx + 0.5) * pi / (2 * n)
        value = (cos(angle - pi / 6) + cos(angle - pi / 3)) / 2
        if value > max(cos(angle), sin(angle)):
            retained += 1
            choose_zero_later += cos(angle) > cos(angle - pi / 3)

    lower = degrees(atan(2 * sqrt(3) - 3))
    upper = 90 - lower
    assert (lower, upper) == pytest.approx((24.896, 65.104), abs=0.0001)
    assert retained / n == pytest.approx((upper - lower) / 90, abs=2 / n)
    prediction = (30 - lower) / (upper - lower)
    assert prediction == pytest.approx(0.127, abs=0.0001)
    assert choose_zero_later / retained == pytest.approx(prediction, abs=5 / n)


def test_figure_matches_displayed_predictive_probabilities() -> None:
    lower = degrees(atan(2 * sqrt(3) - 3))
    expected = ("33.3%", f"{(30 - lower) / (90 - 2 * lower):.1%}")
    root = Path(__file__).resolve().parents[2]
    figure = root / "notes/math/bayesian-preference-discovery/preference-posterior.svg"
    content = " ".join(ElementTree.parse(figure).getroot().itertext())
    for label in expected:
        assert f"Later chooses 0°: {label}" in content
