"""Check local SDE covariance and holdout semantics independently."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest
from scipy.linalg import expm

sys.path.insert(
    0, str(Path(__file__).resolve().parents[2] / "examples/state-estimation")
)

from nonlinear_spring import (
    ACCELERATION_INTENSITY,
    DT,
    TRAIN,
    drift_and_jacobian,
    inputs,
    prediction_step,
    reference,
    replay,
)


def test_augmented_derivative_matches_centered_differences() -> None:
    x = np.array([0.23, -0.5, 0.7, -0.32, 0.65, 0.14, 0.5, 0.6, 0.75])
    u, b = inputs()[0], np.eye(3)
    _, a = drift_and_jacobian(x, u, b)
    d = 1e-6
    slopes = [
        (drift_and_jacobian(x + dx, u, b)[0] - drift_and_jacobian(x - dx, u, b)[0])
        / (2 * d)
        for dx in d * np.eye(len(x))
    ]
    np.testing.assert_allclose(a, np.column_stack(slopes), atol=1e-9)


def test_linear_limit_matches_covariance_block_exponential() -> None:
    x, b, u = np.zeros(6), np.zeros((3, 0)), inputs()[0]
    a = drift_and_jacobian(x, u, b)[1]
    w = np.diag([0.0] * 3 + [ACCELERATION_INTENSITY] * 3)
    block = expm(DT * np.block([[a, w], [np.zeros((6, 6)), -a.T]]))
    f, q = block[:6, :6], block[:6, 6:] @ block[:6, :6].T
    _, integrated_f, integrated_q = prediction_step(x, u, b, substeps=16)
    np.testing.assert_allclose(integrated_f, f, atol=2e-9)
    np.testing.assert_allclose(integrated_q, q, atol=2e-11)


def test_nonlinear_prediction_composes_and_preserves_static_gain() -> None:
    start, b, u = (
        np.array([0.8, -0.4, 0.5, 0.1, -0.2, 0.3, 0.8]),
        np.ones((3, 1)),
        inputs()[0],
    )
    x, f, q = prediction_step(start, u, b)
    a, fa, qa = prediction_step(start, u, b, DT / 2, substeps=2)
    z, fb, qb = prediction_step(a, u, b, DT / 2, substeps=2)
    np.testing.assert_allclose(x, z, atol=1e-14)
    np.testing.assert_allclose(f, fb @ fa, atol=1e-7)
    np.testing.assert_allclose(q, fb @ qa @ fb.T + qb, atol=2e-10)
    assert np.linalg.eigvalsh(q).min() >= -1e-14
    assert x[-1] == pytest.approx(start[-1])
    np.testing.assert_array_equal(q[-1], np.zeros(7))


def test_holdout_fixes_are_never_read() -> None:
    commands = inputs()
    positions = reference(commands, np.array([0.3, 1.1, 1.7]))
    polluted = positions.copy()
    polluted[TRAIN:] = np.nan
    first = replay("Vector", commands, positions, 0.025)
    second = replay("Vector", commands, polluted, 0.025)
    np.testing.assert_array_equal(first.prior, second.prior)
    assert len(first.nis) == TRAIN
