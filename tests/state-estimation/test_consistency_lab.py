"""Verify clock gaps, trial resampling, reference intervals and generated artifacts."""

from __future__ import annotations

import csv
import sys
import xml.etree.ElementTree as ET
from math import sqrt
from pathlib import Path

import pytest

sys.path.insert(
    0, str(Path(__file__).resolve().parents[2] / "examples/state-estimation")
)
from consistency_lab import CONTROL, estimate, lag_one, run, score, wilson
from innovation_dashboard import Diagnostic


def test_equal_nis_does_not_imply_equal_autocorrelation() -> None:
    assert all(
        sum(row) == 0 and sum(v**2 for v in row) / len(row) == 1 for row in CONTROL
    )
    assert lag_one(list(enumerate(CONTROL[0]))) == (0.625, 7)
    assert lag_one(list(enumerate(CONTROL[1]))) == (-0.875, 7)


def test_never_pair_across_missing_clock_ticks() -> None:
    assert lag_one([(0, 1), (1, 1), (3, -1), (4, -1)]) == (0.5, 2)
    assert lag_one([(1, 1), (3, -1)]) == (None, 0)
    assert lag_one([(1, 8), (2, 8)]) == (None, 1)
    with pytest.raises(ValueError, match="clock order"):
        lag_one([(1, 1), (1, -1)])


def test_coverage_and_error_include_missing_but_not_another_phase() -> None:
    a = Diagnostic(0.2, 0, 1, 1, 1, 1)
    b = Diagnostic(0.4, 0, 3, None, None, 1)
    result = score([a, b])
    assert (result.predictions, result.observed, result.pairs) == (2, 1, 0)
    assert (result.mean_nis, result.lag1, result.coverage, result.mse) == (
        1,
        None,
        0.5,
        5,
    )
    with pytest.raises(ValueError, match="one nonempty phase"):
        score([a, Diagnostic(5.2, 1, 0, 0, 0, 1)])


def test_trial_bootstrap_preserves_pairs_and_rmse_definition() -> None:
    draws = [[0, 0], [0, 1], [1, 1]]
    assert estimate([2, 9], draws, paired=[1, 8]) == (1, 1, 1)
    rmse, lo, hi = estimate([1, 9], draws, root=True)
    assert rmse == sqrt(5)
    assert 1 <= lo < rmse < hi <= 3
    assert estimate([1, 9], draws, root=True, paired=[1, 9]) == (0, 0, 0)
    with pytest.raises(ValueError, match="align"):
        estimate([2, 9], draws, paired=[1])


def test_fixed_clock_wilson_interval_handles_boundary_counts() -> None:
    assert wilson(5, 10) == pytest.approx((0.5, 0.236593, 0.763407))
    assert wilson(0, 10)[1] == 0
    assert wilson(10, 10)[2] == 1


def test_bench_artifacts_preserve_counts_and_omit_initializing_fixes(
    tmp_path: Path,
) -> None:
    run(tmp_path, trials=3, bootstrap=99)
    with (tmp_path / "consistency.csv").open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 144
    assert {row["predictions_per_trial"] for row in rows} == {"24"}
    assert {
        (row["phase"], row["fixes_per_trial"], row["pairs_per_trial"])
        for row in rows
        if row["mode"] == "gaps"
    } == {
        ("Driven stage", "24", "23"),
        ("Free spring", "12", "10"),
        ("Damped return", "13", "11"),
    }
    with (tmp_path / "fixed-clock-coverage.csv").open(newline="") as stream:
        clocks = list(csv.DictReader(stream))
    assert len(clocks) == 36
    assert {
        (r["clock_s"], r["fix_present"]) for r in clocks if r["mode"] == "gaps"
    } == {("4", "1"), ("7", "0"), ("12", "0")}
    with (tmp_path / "paired-reset-minus-carry.csv").open(newline="") as stream:
        pairs = list(csv.DictReader(stream))
    assert len(pairs) == 72
    for name in ("same-nis.svg", "bench-fixed-clock-coverage.svg"):
        assert ET.parse(tmp_path / name).getroot().tag.endswith("svg")
