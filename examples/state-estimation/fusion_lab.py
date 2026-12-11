"""Offline lab-stage Gaussian fusion, with covariance and QR realizations."""

from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from numpy.typing import NDArray

FloatArray = NDArray[np.float64]


@dataclass(frozen=True)
class Estimate:
    mean: FloatArray
    covariance: FloatArray


def whiten(
    values: FloatArray, design: FloatArray, covariance: FloatArray
) -> tuple[FloatArray, FloatArray]:
    """Build A, b for ||A x - b||² from z = H x + e, Cov(e) = C."""
    if (
        design.ndim != 2
        or not all(design.shape)
        or values.shape != (design.shape[0],)
        or covariance.shape != (values.size, values.size)
    ):
        raise ValueError("expected z of size m, H of shape (m,n), and C of shape (m,m)")
    if not all(np.isfinite(a).all() for a in (values, design, covariance)):
        raise ValueError("inputs must be finite")
    scale, correlation = _correlation(covariance)
    lower = np.linalg.cholesky(correlation)
    with np.errstate(over="ignore", invalid="ignore"):
        a = np.linalg.solve(lower, design / scale[:, None])
        b = np.linalg.solve(lower, values / scale)
    if not np.isfinite(a).all() or not np.isfinite(b).all():
        raise np.linalg.LinAlgError("whitened observations are not finite")
    return a, b


def _correlation(covariance: FloatArray) -> tuple[FloatArray, FloatArray]:
    variances = np.diag(covariance)
    if np.any(variances <= 0.0):
        raise np.linalg.LinAlgError("covariance must be positive definite")
    scale = np.sqrt(variances)
    # Check skew in dimensionless correlation units, before symmetrizing roundoff.
    with np.errstate(over="ignore", invalid="ignore"):
        normalized = (covariance / scale[:, None]) / scale[None, :]
    roundoff = 64 * np.finfo(np.float64).eps
    if not np.isfinite(normalized).all() or np.any(
        np.abs(normalized - normalized.T) > roundoff
    ):
        raise ValueError("covariance must be symmetric and numerically representable")
    correlation = 0.5 * normalized + 0.5 * normalized.T
    eigenvalues = np.linalg.eigvalsh(correlation)
    if eigenvalues[0] <= roundoff * eigenvalues[-1]:
        raise np.linalg.LinAlgError("covariance is numerically singular or indefinite")
    return scale, correlation


def _checked_estimate(mean: FloatArray, covariance: FloatArray) -> Estimate:
    if not np.isfinite(mean).all() or not np.isfinite(covariance).all():
        raise np.linalg.LinAlgError("estimate is not finite")
    try:
        _correlation(covariance)
    except (ValueError, np.linalg.LinAlgError) as error:
        raise np.linalg.LinAlgError("estimate covariance is not numerically positive definite") from error
    return Estimate(mean, covariance)


def _factor(a: FloatArray, b: FloatArray) -> tuple[FloatArray, FloatArray]:
    q, r = np.linalg.qr(a, mode="reduced")
    with np.errstate(over="ignore", invalid="ignore"):
        rhs = q.T @ b
    if not np.isfinite(r).all() or not np.isfinite(rhs).all():
        raise np.linalg.LinAlgError("QR information factor or right side is not finite")
    return r, rhs


def information_fusion(
    values: FloatArray, design: FloatArray, covariance: FloatArray
) -> Estimate:
    """Form normal equations for comparison; use block diagonal C for independence."""
    a, b = whiten(values, design, covariance)
    if np.linalg.matrix_rank(a) != a.shape[1]:
        raise ValueError("observations do not identify every coordinate")
    with np.errstate(over="ignore", invalid="ignore"):
        precision = a.T @ a
    if not np.isfinite(precision).all():
        raise np.linalg.LinAlgError("normal equations are not finite")
    precision_eigenvalues = np.linalg.eigvalsh(precision)
    threshold = a.shape[1] * np.finfo(np.float64).eps * precision_eigenvalues[-1]
    if precision_eigenvalues[0] <= threshold:
        raise np.linalg.LinAlgError("normal equations lost numerical positive definiteness")
    estimated_covariance = np.linalg.solve(precision, np.eye(a.shape[1]))
    # A general solve can add skew even when the input precision is symmetric.
    estimated_covariance = 0.5 * estimated_covariance + 0.5 * estimated_covariance.T
    # Normalize the observation vector before the dot product: a representable
    # mean can otherwise have an overflowing or underflowing intermediate RHS.
    observation_scale = float(np.max(np.abs(b))) or 1.0
    with np.errstate(over="ignore", invalid="ignore"):
        scaled = b / observation_scale
        # This teaching baseline does not attempt subnormal dot products.
        if np.any((b != 0) & (np.abs(scaled) < np.finfo(np.float64).tiny)):
            raise np.linalg.LinAlgError("observation range is too wide for the baseline")
        rhs = a.T @ scaled
        mean = np.linalg.solve(precision, rhs) * observation_scale
    return _checked_estimate(mean, estimated_covariance)


def qr_information(
    values: FloatArray, design: FloatArray, covariance: FloatArray
) -> tuple[FloatArray, FloatArray]:
    """Return the upper precision factor R and the transformed right side."""
    a, b = whiten(values, design, covariance)
    if np.linalg.matrix_rank(a) != a.shape[1]:
        raise ValueError("observations do not identify every coordinate")
    return _factor(a, b)


def update_factor(
    r: FloatArray,
    rhs: FloatArray,
    values: FloatArray,
    design: FloatArray,
    covariance: FloatArray,
) -> tuple[FloatArray, FloatArray]:
    """Append independent evidence to an existing full-rank information factor."""
    a, b = whiten(values, design, covariance)
    if r.shape != (a.shape[1], a.shape[1]) or rhs.shape != (r.shape[0],):
        raise ValueError("factor and new observations must describe the same state")
    return _factor(np.vstack((r, a)), np.concatenate((rhs, b)))


def from_factor(r: FloatArray, rhs: FloatArray) -> Estimate:
    """Recover the mean and materialize covariance for comparison only."""
    r_inverse = np.linalg.solve(r, np.eye(r.shape[0]))
    with np.errstate(over="ignore", invalid="ignore"):
        covariance = r_inverse @ r_inverse.T
    return _checked_estimate(np.linalg.solve(r, rhs), covariance)


def covariance_intersection(first: Estimate, second: Estimate, weight: float) -> Estimate:
    """Fuse two full-state estimates; weight is selected by the caller."""
    if not 0.0 <= weight <= 1.0:
        raise ValueError("CI weight must be between zero and one")
    if first.mean.ndim != 1 or first.mean.shape != second.mean.shape:
        raise ValueError("CI requires matching full-state vectors")
    if weight in (0.0, 1.0):
        selected = first if weight == 1.0 else second
        if selected.mean.size == 0 or selected.covariance.shape != (selected.mean.size,) * 2:
            raise ValueError("CI requires a covariance for each state coordinate")
        return _checked_estimate(selected.mean, selected.covariance)
    design = np.eye(first.mean.size)
    a1, b1 = whiten(first.mean, design, first.covariance)
    a2, b2 = whiten(second.mean, design, second.covariance)
    a = np.vstack((np.sqrt(weight) * a1, np.sqrt(1.0 - weight) * a2))
    b = np.concatenate((np.sqrt(weight) * b1, np.sqrt(1.0 - weight) * b2))
    return from_factor(*_factor(a, b))


def variance_curve() -> list[tuple[float, float, float, float]]:
    """Actual variance of the equal-weight mean, naive report, and CI bound."""
    design = np.ones((2, 1))
    values = np.array([10.0, 12.0])
    independent = information_fusion(values, design, np.eye(2))
    first = Estimate(values[:1], np.eye(1))
    second = Estimate(values[1:], np.eye(1))
    ci = covariance_intersection(first, second, 0.5)
    return [
        (rho, (1.0 + rho) / 2.0, independent.covariance.item(), ci.covariance.item())
        for rho in (step / 20 for step in range(21))
    ]


def write_outputs(out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    rows = variance_curve()
    with (out / "fusion-variance.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("correlation", "actual_variance_m2", "naive_m2", "ci_bound_m2"))
        writer.writerows(tuple(f"{value:.6f}" for value in row) for row in rows)
    # Inline SVG keeps the lab runnable without a plotting dependency.
    chart = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 650 335" role="img">',
        '<title>Variance of the average as shared error increases</title>',
        '<rect width="650" height="335" fill="white"/>',
        '<g font-family="sans-serif" fill="#182333" font-size="14">',
        '<text x="68" y="26" font-size="20">Two bench readings: what their average really knows</text>',
        '<text x="68" y="54">Position variance (m²)</text>',
    ]
    for v in (0, 0.25, 0.5, 0.75, 1):
        y = 269 - 190 * v
        chart.append(f'<path d="M68 {y:g}H573" stroke="#dce2e7"/>')
        chart.append(f'<text x="57" y="{y + 5:g}" text-anchor="end">{v:g}</text>')
    for rho in (0, 0.25, 0.5, 0.75, 1):
        chart.append(f'<text x="{68 + 505 * rho:g}" y="290" text-anchor="middle">{rho:g}</text>')
    for column, color, dash, label, label_x in (
        (1, "#136a66", "", "Actual", 69),
        (2, "#9b4421", "7 4", "Reported assuming independence", 192),
        (3, "#3e4f8c", "2 4", "CI variance bound", 455),
    ):
        points = " ".join(f"{68 + 505 * row[0]:.2f},{269 - 190 * row[column]:.2f}" for row in rows)
        chart.append(
            f'<polyline points="{points}" fill="none" stroke="{color}" '
            f'stroke-width="3" stroke-dasharray="{dash or "none"}"/>'
        )
        chart.append(f'<text x="{label_x}" y="328" fill="{color}">{label}</text>')
    chart.append('<text x="320" y="310" text-anchor="middle">Error correlation ρ</text></g></svg>')
    (out / "fusion-variance.svg").write_text("\n".join(chart) + "\n", encoding="utf-8")


def conditioning_demo(eps: float) -> tuple[float, float | None, float]:
    """Compare solution error with almost identical columns, not just residuals."""
    design = np.array([[1.0, 1.0 - eps], [1.0, 1.0], [1.0, 1.0 + eps]])
    covariance = np.eye(3)
    truth = np.array([1.0, -1.0])
    values = design @ truth
    condition = float(np.linalg.cond(design))
    try:
        normal = information_fusion(values, design, covariance)
        normal_error = float(np.linalg.norm(normal.mean - truth))
    except np.linalg.LinAlgError:
        normal_error = None
    factor, rhs = qr_information(values, design, covariance)
    qr_error = float(np.linalg.norm(np.linalg.solve(factor, rhs) - truth))
    return condition, normal_error, qr_error


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    write_outputs(args.out)
    for eps in (0.1, 1e-5, 1e-9):
        condition, normal, qr = conditioning_demo(eps)
        normal_text = "rejected" if normal is None else f"{normal:.3g}"
        print(f"eps={eps:g} cond(A)={condition:.3g} normal={normal_text} QR={qr:.3g}")


if __name__ == "__main__":
    main()
