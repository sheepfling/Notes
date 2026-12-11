"""Independent analytic checks for the bench fusion lab."""

import sys
from pathlib import Path
import xml.etree.ElementTree as ET

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "examples/state-estimation"))

from fusion_lab import (
    Estimate,
    conditioning_demo,
    covariance_intersection,
    from_factor,
    information_fusion,
    qr_information,
    update_factor,
    write_outputs,
)


def test_independent_readings() -> None:
    z, h, c = np.array([10.0, 12.0]), np.ones((2, 1)), np.diag([1.0, 4.0])
    for result in (information_fusion(z, h, c), from_factor(*qr_information(z, h, c))):
        assert result.mean.item() == pytest.approx(10.4)
        assert result.covariance.item() == pytest.approx(0.8)


def test_known_cross_covariance_changes_both_answers() -> None:
    z, h = np.array([10.0, 12.0]), np.ones((2, 1))
    c = np.array([[1.0, 0.5], [0.5, 4.0]])
    for result in (information_fusion(z, h, c), from_factor(*qr_information(z, h, c))):
        assert result.mean.item() == pytest.approx(10.25)
        assert result.covariance.item() == pytest.approx(0.9375)


def test_partial_measurement_and_incremental_qr() -> None:
    first_z, first_h = np.array([10.0, 3.0]), np.eye(2)
    first_c = np.array([[4.0, 2.0], [2.0, 4.0]])
    last_z, last_h, last_c = np.array([12.0]), np.array([[1.0, 0.0]]), np.array([[4.0]])
    r, rhs = qr_information(first_z, first_h, first_c)
    increment = from_factor(*update_factor(r, rhs, last_z, last_h, last_c))
    z, h = np.concatenate((first_z, last_z)), np.vstack((first_h, last_h))
    c = np.array([[4.0, 2.0, 0.0], [2.0, 4.0, 0.0], [0.0, 0.0, 4.0]])
    batch = from_factor(*qr_information(z, h, c))
    for result in (batch, increment):
        np.testing.assert_allclose(result.mean, [11.0, 3.5])
        np.testing.assert_allclose(result.covariance, [[2.0, 1.0], [1.0, 3.5]])


def test_duplicate_is_not_two_observations() -> None:
    z, h = np.array([10.0, 10.0]), np.ones((2, 1))
    assert information_fusion(z, h, np.eye(2)).covariance.item() == pytest.approx(0.5)
    for scale in (1.0, 2.0, 7.0):
        with pytest.raises(np.linalg.LinAlgError, match="singular"):
            qr_information(z, h, scale * np.ones((2, 2)))
    single = Estimate(z[:1], np.eye(1))
    for weight in (0.0, 0.5, 1.0):
        fused = covariance_intersection(single, single, weight)
        assert fused.mean.item() == pytest.approx(10.0)
        assert fused.covariance.item() == pytest.approx(1.0)


def test_ci_full_state_contract_and_equal_uncertainty() -> None:
    first = Estimate(np.array([10.0]), np.eye(1))
    second = Estimate(np.array([12.0]), np.eye(1))
    fused = covariance_intersection(first, second, 0.5)
    assert fused.mean.item() == pytest.approx(11.0)
    assert fused.covariance.item() == pytest.approx(1.0)
    with pytest.raises(ValueError, match="weight"):
        covariance_intersection(first, second, 1.01)


def test_rank_and_symmetry_checks() -> None:
    with pytest.raises(ValueError, match="identify"):
        qr_information(np.ones(2), np.ones((2, 2)), np.eye(2))
    with pytest.raises(ValueError, match="symmetric"):
        information_fusion(np.ones(2), np.ones((2, 1)), np.array([[1.0, 0.5], [0.0, 1.0]]))


def test_floating_point_skew_is_symmetrized_before_whitening() -> None:
    z, h = np.array([10.0, 12.0]), np.ones((2, 1))
    symmetric = np.array([[1.0, 0.5], [0.5, 4.0]])
    perturbed = symmetric.copy()
    perturbed[0, 1] = np.nextafter(0.5, 1.0)
    result = from_factor(*qr_information(z, h, perturbed))
    expected = from_factor(*qr_information(z, h, symmetric))
    np.testing.assert_allclose(result.mean, expected.mean)
    np.testing.assert_allclose(result.covariance, expected.covariance)


def test_ci_accepts_a_multivariate_information_result() -> None:
    design = np.array([[1.0, 0.0], [0.0, 1.0], [0.0, 1.0]])
    values = np.array([10.0, 3.0, 5.0])
    covariance = np.array([[4.0, 1.0, 0.0], [1.0, 2.0, 0.0], [0.0, 0.0, 1.0]])
    first = information_fusion(values, design, covariance)
    assert first.mean[1] == pytest.approx(13.0 / 3.0)
    fused = covariance_intersection(first, first, 0.5)
    np.testing.assert_allclose(fused.mean, first.mean)
    np.testing.assert_allclose(fused.covariance, first.covariance)


def test_ci_accepts_moderately_ill_conditioned_normal_output() -> None:
    rng = np.random.default_rng(2)
    left, _ = np.linalg.qr(rng.normal(size=(6, 4)))
    right, _ = np.linalg.qr(rng.normal(size=(4, 4)))
    design = (left * np.geomspace(1.0, 1e-3, 4)) @ right
    values = design @ np.arange(4.0)
    estimate = information_fusion(values, design, np.eye(6))
    np.testing.assert_array_equal(estimate.covariance, estimate.covariance.T)
    result = covariance_intersection(estimate, estimate, 0.5)
    np.testing.assert_allclose(result.mean, estimate.mean, atol=1e-9)
    np.testing.assert_allclose(result.covariance, estimate.covariance, rtol=1e-9)


def test_materialization_rejects_covariance_lost_to_roundoff() -> None:
    eps = 1e-9
    design = np.array([[1.0, 1.0 - eps], [1.0, 1.0], [1.0, 1.0 + eps]])
    truth = np.array([1.0, -1.0])
    factor, rhs = qr_information(design @ truth, design, np.eye(3))
    np.testing.assert_allclose(np.linalg.solve(factor, rhs), truth, atol=1e-5)
    with pytest.raises(np.linalg.LinAlgError, match="estimate covariance"):
        from_factor(factor, rhs)


@pytest.mark.parametrize(
    ("reading", "slope", "expected"), [(1e308, 2.0, 5e307), (1e-230, 1e-100, 1e-130)]
)
def test_normal_rhs_is_scaled(reading: float, slope: float, expected: float) -> None:
    result = information_fusion(np.array([reading]), np.array([[slope]]), np.eye(1))
    assert result.mean.item() == pytest.approx(expected, abs=0)


def test_normal_baseline_rejects_scaling_that_would_erase_an_observation() -> None:
    with pytest.raises(np.linalg.LinAlgError, match="observation range"):
        information_fusion(np.array([1e300, 1e-300]), np.eye(2), np.eye(2))


def test_normal_baseline_declines_subnormal_dot_products() -> None:
    smallest = np.nextafter(0.0, 1.0)
    values = np.array([1.25, smallest])
    h = np.diag([1.0, 0.5])
    with pytest.raises(np.linalg.LinAlgError, match="observation range"):
        information_fusion(values, h, np.eye(2))


def test_ci_endpoint_does_not_whiten_the_ignored_input() -> None:
    wanted = Estimate(np.array([3.0]), np.eye(1))
    ignored = Estimate(np.array([1e220]), np.array([[1e-200]]))
    assert covariance_intersection(ignored, wanted, 0.0).mean.item() == 3.0
    assert covariance_intersection(wanted, ignored, 1.0).mean.item() == 3.0


def test_materialization_and_whitening_share_a_covariance_tolerance() -> None:
    factor = np.array([[1.0, 1.0], [0.0, 1e-7]])
    with pytest.raises(np.linalg.LinAlgError, match="estimate covariance"):
        from_factor(factor, np.ones(2))


def test_qr_rejects_nonfinite_information_vectors() -> None:
    with pytest.raises(np.linalg.LinAlgError, match="QR information"):
        qr_information(np.full(2, 1.5e308), np.ones((2, 1)), np.eye(2))
    with pytest.raises(np.linalg.LinAlgError, match="QR information"):
        update_factor(np.ones((1, 1)), np.array([1.5e308]), np.array([1.5e308]),
                      np.ones((1, 1)), np.eye(1))


def test_conditioning_and_reproducible_outputs(tmp_path: Path) -> None:
    condition, normal_error, qr_error = conditioning_demo(1e-9)
    assert condition > 1e9
    assert normal_error is None
    assert qr_error < 1e-5
    write_outputs(tmp_path / "first")
    write_outputs(tmp_path / "second")
    for name in ("fusion-variance.csv", "fusion-variance.svg"):
        assert (tmp_path / "first" / name).read_bytes() == (tmp_path / "second" / name).read_bytes()
    csv = (tmp_path / "first" / "fusion-variance.csv").read_text().splitlines()
    assert csv[1] == "0.000000,0.500000,0.500000,1.000000"
    assert csv[-1] == "1.000000,1.000000,0.500000,1.000000"
    ET.parse(tmp_path / "first" / "fusion-variance.svg")
