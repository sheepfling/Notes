"""Check gravity derivatives, coast propagation, and paired observation semantics."""

from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(
    0, str(Path(__file__).resolve().parents[2] / "examples/state-estimation")
)

from orbital_coast import (
    DT,
    MODELS,
    STEPS,
    gravity_step,
    local_gravity,
    observe,
    reference,
    replay,
)


def test_inverse_square_gradient_matches_centered_difference() -> None:
    position = np.array([0.8, 0.6, -0.2])
    acceleration, derivative = local_gravity(position)
    np.testing.assert_allclose(np.linalg.norm(acceleration), 1 / (position @ position))
    columns = [
        (local_gravity(position + dx)[0] - local_gravity(position - dx)[0]) / 2e-6
        for dx in 1e-6 * np.eye(3)
    ]
    np.testing.assert_allclose(derivative, np.column_stack(columns), atol=1e-9)


def test_gravity_step_converges_to_independent_circular_oracle() -> None:
    x = np.array([1, 0, 0, 0, 0.8, 0.6])
    p = 1e-4 * np.eye(6)
    exact = reference(np.array([DT]), 0)[0]
    coarse, _ = gravity_step(x, p, 1e-7, subdivisions=1)
    fine, prior = gravity_step(x, p, 1e-7, subdivisions=4)
    assert np.linalg.norm(fine[:3] - exact) < np.linalg.norm(coarse[:3] - exact) / 100
    np.testing.assert_allclose(prior, prior.T)
    assert np.linalg.eigvalsh(prior).min() > 0


@pytest.mark.parametrize("model", MODELS)
def test_shared_fixes_and_no_innovation_in_gaps(model: str) -> None:
    positions = reference(np.arange(-1, STEPS + 1, dtype=float) * DT, 0.04)
    normal = observe(positions, 0.001, 2, gaps=True)
    shifted = observe(positions, 0.001, 2, gaps=True, gap_shift=30)
    np.testing.assert_array_equal(normal.readings, shifted.readings)
    assert int(normal.available.sum()) == int(shifted.available.sum()) == 237
    assert not np.array_equal(normal.available, shifted.available)
    result = replay(normal, model, 0.001, 0.001)
    assert result.prior.shape == (STEPS, 3)
    assert np.isfinite(result.prior).all()
    np.testing.assert_array_equal(np.isnan(result.nis), ~normal.available)
    readings = normal.readings.copy()
    readings[~normal.available] += 100
    altered = replay(replace(normal, readings=readings), model, 0.001, 0.001)
    np.testing.assert_array_equal(altered.prior, result.prior)
