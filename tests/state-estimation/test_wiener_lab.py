"""Analytic and end-to-end checks for the motion-stage comparison."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(
    0, str(Path(__file__).resolve().parents[2] / "examples/state-estimation")
)
from wiener_lab import process_covariance, replay, run, transition


@pytest.mark.parametrize(
    ("n", "wiener", "held_var"), [(2, 1 / 3, 1 / 4), (3, 1 / 20, 1 / 36)]
)
def test_closed_form(n: int, wiener: float, held_var: float) -> None:
    for held, expected in [(False, wiener), (True, held_var)]:
        q = process_covariance(n, 1, 1, held=held)
        assert q[0][0] == pytest.approx(expected)
        assert q[-1][-1] == 1
        assert process_covariance(n, 0, 1, held=held) == [[0] * n] * n


@pytest.mark.parametrize("n", [2, 3])
def test_interval_composition(n: int) -> None:
    f = transition(n, 0.7)
    for held in (False, True):
        earlier = process_covariance(n, 0.3, 1.2, held=held)
        later = process_covariance(n, 0.7, 1.2, held=held)
        whole = process_covariance(n, 1.0, 1.2, held=held)
        position_variance = later[0][0] + sum(
            f[0][i] * earlier[i][j] * f[0][j] for i in range(n) for j in range(n)
        )
        if held:
            assert position_variance > whole[0][0]
        else:
            assert position_variance == pytest.approx(whole[0][0])


def test_first_update() -> None:
    mean, sigma = replay(3, (0.0,), (2.0,), held=False)
    assert mean[0] == pytest.approx(2 / 1.09)
    assert sigma[0] ** 2 == pytest.approx(0.09 / 1.09)


def test_replay_writes_both_plots(tmp_path: Path) -> None:
    scores = run(tmp_path, 3)
    assert len(scores) == 4
    assert all(score > 0 for score in scores.values())
    assert sorted(p.name for p in tmp_path.iterdir()) == [
        "stage-estimates.svg",
        "stage-uncertainty.svg",
    ]
