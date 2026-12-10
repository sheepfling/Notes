"""Verify coefficients, independent held-input truth, and holdout semantics."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(
    0, str(Path(__file__).resolve().parents[2] / "examples/state-estimation")
)

from actuator_gains import (
    MODELS,
    TRAIN,
    commands,
    discrete,
    replay,
    sensitivity_rank,
    truth,
)


def test_held_input_transition_matches_independent_reference() -> None:
    inputs = commands(3)
    for model in MODELS:
        scalar = model == "Scalar"
        gains = np.array([1.1, 1.1, 1.1] if scalar else [1.2, 0.8, 1.4])
        if model == "Fixed":
            gains = np.ones(3)
        expected = truth(inputs, gains)
        x = np.concatenate(
            (np.zeros(6), gains[:1] if scalar else gains if model == "Vector" else [])
        )
        positions = []
        for u in inputs:
            f, q, mean_input = discrete(model, u)
            x = f @ x + mean_input
            np.testing.assert_allclose(q, q.T)
            assert np.linalg.eigvalsh(q).min() >= -1e-15
            positions.append(x[:3])
        np.testing.assert_allclose(positions, expected, atol=1e-13)


def test_holdout_cannot_update_and_blank_axes_do_not_become_observable() -> None:
    inputs = commands(1)
    assert sensitivity_rank(inputs) == 1
    assert sensitivity_rank(commands(3)) == 3
    clean = truth(inputs, np.array([1.2, 0.65, 1.5]))
    polluted = clean.copy()
    polluted[TRAIN:] = np.nan
    for model in MODELS:
        base = replay(model, inputs, clean, 0.06)
        trial = replay(model, inputs, polluted, 0.06)
        assert len(trial.normalized_innovations) == TRAIN
        np.testing.assert_array_equal(trial.prior_position, base.prior_position)
        if model == "Vector":
            assert trial.gain_sd[1:] == pytest.approx([0.35, 0.35])
            assert trial.gain_sd[0] < 0.015
            assert trial.gain_mean[1:] == pytest.approx([1, 1])
