"""Numerical checks for the prior position-only consistency study."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(
    0, str(Path(__file__).resolve().parents[2] / "examples/state-estimation")
)

from mercury_monte_carlo import position_nees, run, summarize


def test_nees_whitens_correlated_position_errors() -> None:
    factor = np.array([[2, 0, 0], [1, 3, 0], [0, 1, 4]], dtype=float)
    residual = np.array([[1, 2, -2], [0, -3, 2]], dtype=float)
    error = residual @ factor.T
    covariance = np.repeat((factor @ factor.T)[None], 2, axis=0)
    np.testing.assert_allclose(position_nees(error, covariance), [9, 13])


def test_bootstrap_resamples_complete_trial_values() -> None:
    indices = np.array([[0, 0], [0, 1], [1, 0], [1, 1]])
    assert summarize(np.array([1.0, 5.0]), indices) == pytest.approx(
        {"mean": 3.0, "low": 1.15, "high": 4.85}
    )


def test_small_grid_treats_missing_fixes_differently_from_missing_truth() -> None:
    result = run(3, cases=((0.04, 1.0, "regular"), (0.04, 1.0, "gaps")))
    rows = result["summaries"]
    assert isinstance(rows, list) and len(rows) == 24
    for row in rows:
        assert row["trials"] == 3
        assert row["fix_rows"] <= row["prediction_rows"]
        if row["fix_rows"] == row["prediction_rows"]:
            assert row["gap_nees"] is None
        else:
            assert row["gap_nees"] is not None
        for metric in (row["nis"], row["nees"]):
            assert 0 <= metric["low"] <= metric["high"]
    assert len(result["trials"]) == 72


def test_epoch_export_preserves_gap_and_physical_units() -> None:
    from mercury_monte_carlo import epoch_metrics
    from orbital_coast import LENGTH_KM

    error = np.zeros((3, 2, 3))
    error[:, :, 0] = 1 / LENGTH_KM
    covariance = np.repeat((np.eye(3) / LENGTH_KM**2)[None, None], 3, axis=0)
    covariance = np.repeat(covariance, 2, axis=1)
    nis = np.tile([1.5, np.nan], (3, 1))
    nees = np.tile([2.0, 3.0], (3, 1))
    columns = epoch_metrics(error, covariance, nis, nees, np.array([True, False]))
    assert columns["rmse_km"] == pytest.approx([1, 1])
    assert columns["p90_error_km"] == pytest.approx([1, 1])
    assert columns["reported_rms_km"] == pytest.approx([np.sqrt(3)] * 2)
    assert columns["mean_nis_per_dimension"] == [1.5, None]
    assert columns["mean_position_nees_per_dimension"] == [2, 3]
