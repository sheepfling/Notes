"""Offline estimation lesson for an already-orbiting fictional satellite."""

from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
from math import pi, sqrt
from pathlib import Path
from typing import Final, Literal

import numpy as np
from estimation_lab import Curve, draw_svg
from numpy.typing import NDArray
from wiener_lab import process_covariance, transition

Array = NDArray[np.float64]
Model = Literal["CWCV", "CWCA", "Gravity only"]
MODELS: Final[tuple[Model, ...]] = ("CWCV", "CWCA", "Gravity only")
GRIDS: Final = (
    (2e-4, 2e-3, 2e-2, 2e-1, 2.0, 20.0),
    (5e-5, 5e-4, 5e-3, 5e-2, 0.5, 5.0),
    (0.0, 1e-9, 1e-7, 1e-5),
)
DT: Final = 2 * pi / 90
LENGTH_KM: Final = 7000.0
TIME_S: Final = 930.0
STEPS: Final = 270
MISSING: Final = ((80, 100), (175, 188))


@dataclass(frozen=True)
class Observations:
    startup: Array
    readings: Array
    available: NDArray[np.bool_]


@dataclass(frozen=True)
class Trace:
    prior: Array
    position_covariance: Array
    nis: Array


def reference(times: Array, eccentricity: float) -> Array:
    """Analytic Kepler ellipse, evaluated independently of the filter integrator."""
    if not 0 <= eccentricity <= 0.07:
        raise ValueError(
            "choose an already-orbiting ellipse with eccentricity in 0..0.07"
        )
    angle = times.copy()
    for _ in range(8):
        angle -= (angle - eccentricity * np.sin(angle) - times) / (
            1 - eccentricity * np.cos(angle)
        )
    x = np.cos(angle) - eccentricity
    y = sqrt(1 - eccentricity**2) * np.sin(angle)
    # Tilt into all three axes. The rendering clock is independent of the orbit plane.
    return np.column_stack((x, 0.8 * y, 0.6 * y))


def observe(
    positions: Array, sigma: float, seed: int, *, gaps: bool, gap_shift: int = 0
) -> Observations:
    """Generate all draws even if a reading is omitted; only the mask changes."""
    if not np.isfinite(sigma) or sigma <= 0:
        raise ValueError("measurement standard deviation must be finite and positive")
    all_readings = positions + np.random.default_rng(seed).normal(
        0, sigma, positions.shape
    )
    mask = np.ones(len(positions) - 2, dtype=bool)
    if gaps:
        for start, stop in MISSING:
            mask[start + gap_shift : stop + gap_shift] = False
    return Observations(all_readings[:2], all_readings[2:], mask)


def local_gravity(position: Array) -> tuple[Array, Array]:
    """Acceleration and position derivative for unit gravitational parameter."""
    inv_r = 1.0 / np.linalg.norm(position)
    inv_r3 = inv_r**3
    return (
        -position * inv_r3,
        3 * inv_r**5 * np.outer(position, position) - inv_r3 * np.eye(3),
    )


def gravity_step(
    x: Array, p: Array, q: float, *, subdivisions: int = 2
) -> tuple[Array, Array]:
    """Integrate mean and local covariance together over one sample interval."""
    identity = np.eye(3)
    noise = np.zeros((6, 6))
    noise[3:, 3:] = q * identity

    def derivative(state: Array, cov: Array) -> tuple[Array, Array]:
        acceleration, gradient = local_gravity(state[:3])
        a = np.zeros((6, 6))
        a[:3, 3:], a[3:, :3] = identity, gradient
        ap = a @ cov
        return np.concatenate((state[3:], acceleration)), ap + ap.T + noise

    h = DT / subdivisions
    for _ in range(subdivisions):
        x1, p1 = derivative(x, p)
        x2, p2 = derivative(x + h * x1 / 2, p + h * p1 / 2)
        x3, p3 = derivative(x + h * x2 / 2, p + h * p2 / 2)
        x4, p4 = derivative(x + h * x3, p + h * p3)
        x = x + h * (x1 + 2 * x2 + 2 * x3 + x4) / 6
        p = p + h * (p1 + 2 * p2 + 2 * p3 + p4) / 6
    return x, (p + p.T) / 2


def replay(obs: Observations, model: Model, sigma: float, q: float) -> Trace:
    """Log priors before updating, and never assimilate omitted observations."""
    order = 3 if model == "CWCA" else 2
    axes = np.eye(3)
    f = np.kron(transition(order, DT), axes)
    noise = np.kron(process_covariance(order, DT, q, held=False), axes)
    m = 3 * order
    x = np.zeros(m)
    x[:3] = obs.startup[1]
    x[3:6] = (obs.startup[1] - obs.startup[0]) / DT
    p = np.zeros((m, m))
    p[:3, :3] = sigma**2 * axes
    p[:3, 3:6] = p[3:6, :3] = (sigma**2 / DT) * axes
    p[3:6, 3:6] = (2 * sigma**2 / DT**2 + 0.07**2) * axes
    if order == 3:
        p[6:, 6:] = axes
    r = sigma**2 * axes
    prior = np.empty_like(obs.readings)
    position_covariance = np.empty((len(obs.readings), 3, 3))
    nis = np.full(len(obs.readings), np.nan)
    for k, (z, available) in enumerate(zip(obs.readings, obs.available, strict=True)):
        if model == "Gravity only":
            x, p = gravity_step(x, p, q)
        else:
            x, p = f @ x, f @ p @ f.T + noise
        prior[k] = x[:3]
        position_covariance[k] = p[:3, :3]
        if not available:
            continue
        e, s = z - x[:3], p[:3, :3] + r
        gain = np.linalg.solve(s, p[:3]).T
        nis[k] = e @ np.linalg.solve(s, e)
        x = x + gain @ e
        j = np.eye(m)
        j[:, :3] -= gain
        p = j @ p @ j.T + gain @ r @ gain.T
        p = (p + p.T) / 2
    return Trace(prior, position_covariance, nis)


def intensities(times: Array) -> tuple[float, ...]:
    """One nominal calibration fixture, disjoint from every evaluation seed."""
    nominal = reference(times, 0.04)
    sigma = 1.0 / LENGTH_KM
    streams = [observe(nominal, sigma, k, gaps=False) for k in range(10_000, 10_004)]

    def loss(model: Model, q: float) -> float:
        return sum(
            float(np.sum((replay(obs, model, sigma, q).prior - nominal[2:]) ** 2))
            for obs in streams
        )

    return tuple(
        min(grid, key=lambda q: loss(model, q))
        for model, grid in zip(MODELS, GRIDS, strict=True)
    )


def run(
    out: Path, eccentricity: float, sigma_km: float, trials: int, gap_shift: int = 0
) -> None:
    out.mkdir(parents=True, exist_ok=True)
    times = np.arange(-1, STEPS + 1, dtype=float) * DT
    positions = reference(times, eccentricity)
    reference_scored = positions[2:]
    sigma = sigma_km / LENGTH_KM
    calibrated = intensities(times)
    labels = ("regular", "gaps")
    colors = ("#225888", "#a95220", "#087567")
    trace_rows: list[tuple[object, ...]] = []
    curves: list[Curve] = []
    innovations: list[Curve] = []
    gap_hours = tuple(times[2:] * TIME_S / 3600)
    with (out / "orbital-summary.csv").open("w", newline="", encoding="utf-8") as fp:
        writer = csv.writer(fp)
        writer.writerow(
            (
                "case",
                "model",
                "intensity_normalized",
                "trials",
                "predictions",
                "fixes",
                "rmse_km",
                "gap_rmse_km",
                "mean_nis_per_dimension",
            )
        )
        for gaps, case in zip((False, True), labels, strict=True):
            streams = [
                observe(positions, sigma, k, gaps=gaps, gap_shift=gap_shift)
                for k in range(trials)
            ]
            exhibit = observe(positions, sigma, 731, gaps=gaps, gap_shift=gap_shift)
            mask = streams[0].available
            for model, q, color in zip(MODELS, calibrated, colors, strict=True):
                traces = [replay(stream, model, sigma, q) for stream in streams]
                errors = np.stack(
                    [
                        np.linalg.norm(t.prior - reference_scored, axis=1) * LENGTH_KM
                        for t in traces
                    ]
                )
                mean_nis = float(np.nanmean(np.stack([t.nis for t in traces])) / 3)
                writer.writerow(
                    (
                        case,
                        model,
                        q,
                        trials,
                        errors.size,
                        trials * int(mask.sum()),
                        f"{np.sqrt(np.mean(errors**2)):.6f}",
                        f"{np.sqrt(np.mean(errors[:, ~mask] ** 2)):.6f}"
                        if gaps
                        else "",
                        f"{mean_nis:.6f}",
                    )
                )
                if not gaps:
                    continue
                demo = replay(exhibit, model, sigma, q)
                radius = (
                    np.linalg.norm(demo.prior - reference_scored, axis=1) * LENGTH_KM
                )
                curves.append(
                    Curve(model, color, gap_hours, tuple(np.log10(1 + radius)))
                )
                innovations.append(
                    Curve(
                        model,
                        color,
                        tuple(
                            h for h, valid in zip(gap_hours, mask, strict=True) if valid
                        ),
                        tuple(np.log10(1 + demo.nis[mask] / 3)),
                        markers_only=True,
                    )
                )
                for i, (h, err, nis, present) in enumerate(
                    zip(gap_hours, radius, demo.nis, mask, strict=True), 1
                ):
                    trace_rows.append(
                        (
                            model,
                            i,
                            f"{h:.7f}",
                            int(present),
                            f"{err:.6f}",
                            f"{nis / 3:.6f}" if present else "",
                        )
                    )
    draw_svg(
        out / "orbital-coast-error.svg",
        "The prediction still moves when fixes stop",
        "Three synthetic laps. Seed 731. The CSV marks each missing fix.",
        "Elapsed hours",
        "log10(1 + prior error in km)",
        curves,
    )
    draw_svg(
        out / "orbital-innovations.svg",
        "No reading means no innovation",
        "Same coast and sample clock. Dots mark retained observations only.",
        "Elapsed hours",
        "log10(1 + NIS per dimension)",
        innovations,
    )
    with (out / "orbital-trace.csv").open("w", newline="", encoding="utf-8") as fp:
        writer = csv.writer(fp)
        writer.writerow(
            (
                "model",
                "step",
                "elapsed_h",
                "fix_present",
                "prior_error_km",
                "nis_per_dimension",
            )
        )
        writer.writerows(trace_rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--eccentricity", type=float, default=0.04)
    parser.add_argument("--noise-km", type=float, default=1.0)
    parser.add_argument(
        "--gap-shift",
        type=int,
        default=0,
        help="move both coast outages by this many samples",
    )
    parser.add_argument("--trials", type=int, default=16)
    args = parser.parse_args()
    if not 1 <= args.trials <= 128 or not 0.05 <= args.noise_km <= 20:
        parser.error("use 1..128 trials and 0.05..20 km of noise")
    if not 0 <= args.eccentricity <= 0.07:
        parser.error("eccentricity must be in 0..0.07")
    if not -60 <= args.gap_shift <= 60:
        parser.error("gap shift must be in -60..60 samples")
    run(args.out, args.eccentricity, args.noise_km, args.trials, args.gap_shift)


if __name__ == "__main__":
    main()
