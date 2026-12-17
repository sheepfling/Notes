"""Check the preference posterior independently of its derivation."""

from fractions import Fraction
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

def test_single_choice_updates_group_prior() -> None:
    angles = (0, pi / 4, pi / 2)
    masses = ((2, 6, 2), (4, 2, 4))
    winners = [
        (cos(angle - pi / 6) + cos(angle - pi / 3)) / 2
        > max(cos(angle), sin(angle))
        for angle in angles
    ]
    likelihoods = tuple(
        Fraction(sum(mass for mass, wins in zip(row, winners) if wins), sum(row))
        for row in masses
    )

    assert likelihoods == (Fraction(3, 5), Fraction(1, 5))
    assert sum(likelihoods) / 2 == Fraction(2, 5)
    posterior = tuple(val / sum(likelihoods) for val in likelihoods)
    assert posterior == (Fraction(3, 4), Fraction(1, 4))
    assert sum(p * val for p, val in zip(posterior, likelihoods)) == Fraction(1, 2)


def test_unknown_population_prior_predicts_a_different_menu() -> None:
    # Three taste directions: only the first wins the original menu;
    # the first two win the next menu. Unit Dirichlet parameters sum to 4.
    alpha = (1, 1, 2)
    total = sum(alpha)

    # Compute the prior joint likelihood of the two choices via Dirichlet
    # second moments, then divide by the first choice's prior probability.
    joint = sum(
        Fraction(alpha[0] * (alpha[j] + (j == 0)), total * (total + 1))
        for j in (0, 1)
    )
    evidence = Fraction(alpha[0], total)
    assert joint / evidence == Fraction(3, 5)
    assert Fraction(alpha[0] + 1, total + 1) == Fraction(2, 5)


def test_same_conditional_arc_different_choice_evidence() -> None:
    width = pi / 2 - 2 * atan(2 * sqrt(3) - 3)
    quadrant = width / (pi / 2)
    circle = width / (2 * pi)
    assert quadrant == pytest.approx(0.44675, abs=0.00001)
    assert circle == pytest.approx(0.11169, abs=0.00001)
    assert quadrant / circle == 4


def test_exact_menu_design_posterior() -> None:
    from runpy import run_path

    root = Path(__file__).resolve().parents[2]
    path = root / "notes/math/bayesian-preference-discovery/simulate_menu_design.py"
    posterior_mean = run_path(str(path))["posterior_mean"]

    assert posterior_mean(0, 0, 0, 0) == pytest.approx((1 / 3,) * 3)
    assert posterior_mean(1, 0, 0, 0) == pytest.approx((1 / 4, 3 / 8, 3 / 8))
    assert posterior_mean(0, 0, 1, 0) == pytest.approx((1 / 4, 1 / 4, 1 / 2))
    # Four likelihood terms have weights 1:2:1:1 after integration.
    assert posterior_mean(1, 0, 0, 1) == pytest.approx((7 / 25, 11 / 25, 7 / 25))

    p1, p2, p3 = posterior_mean(80, 20, 0, 0)
    assert p1 == pytest.approx(21 / 103)
    assert p2 == pytest.approx(p3)
    assert p1 + p2 + p3 == pytest.approx(1)
