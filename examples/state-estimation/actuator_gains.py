"""Compare static calibration gains on a simulated laboratory motion table."""

from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
from functools import lru_cache
from math import cos, exp, sin, sqrt
from pathlib import Path
from typing import Final, Literal

import numpy as np
from estimation_lab import Curve, draw_svg
from numpy.typing import NDArray
from scipy.linalg import expm

Array = NDArray[np.float64]
Model = Literal["Fixed", "Scalar", "Vector"]
MODELS: Final[tuple[Model, ...]] = ("Fixed", "Scalar", "Vector")
DT: Final = 0.25
TRAIN: Final = 120
EVAL: Final = 60
K: Final = 1.2
DAMP: Final = 0.7
PROCESS: Final = 3e-5


@dataclass(frozen=True)
class Case:
    name: str
    split_gains: bool
    train_axes: int


CASES: Final = (
    Case("shared-rich", False, 3),
    Case("split-rich", True, 3),
    Case("split-x-only", True, 1),
)


@dataclass(frozen=True)
class Result:
    prior_position: Array
    prior_covariance: Array
    normalized_innovations: Array
    gain_mean: Array
    gain_sd: Array


def commands(train_axes: int) -> tuple[tuple[float, float, float], ...]:
    # The experimenter knows the drive inputs including the held-out window.
    phases = (
        (1.25, -0.5, 0.75),
        (-1.0, 1.0, 0.25),
        (0.5, -1.25, -1.0),
        (-0.75, 0.75, -0.5),
    )
    return tuple(
        phases[(k // 8) % len(phases)]
        if k >= TRAIN or train_axes == 3
        else (phases[(k // 8) % len(phases)][0], 0.0, 0.0)
        for k in range(TRAIN + EVAL)
    )


def truth(inputs: tuple[tuple[float, float, float], ...], gains: Array) -> Array:
    """Closed-form held-setpoint responses, independent of the matrix exponential."""
    omega = sqrt(K - DAMP**2 / 4)
    s, c, decay = sin(omega * DT), cos(omega * DT), exp(-DAMP * DT / 2)
    x, v = np.zeros(3), np.zeros(3)
    positions = []
    for command in inputs:
        equilibrium = np.asarray(command) * gains / K
        offset = x - equilibrium
        x = equilibrium + decay * (offset * c + (v + DAMP * offset / 2) * s / omega)
        v = decay * (v * c - (K * offset + DAMP * v / 2) * s / omega)
        positions.append(x)
    return np.stack(positions)


@lru_cache(maxsize=32)
def discrete(
    model: Model, command: tuple[float, float, float]
) -> tuple[Array, Array, Array]:
    """Exact held-input transition and integrated white acceleration covariance."""
    n = {"Fixed": 7, "Scalar": 7, "Vector": 9}[model]
    a = np.zeros((n, n))
    a[:3, 3:6] = np.eye(3)
    a[3:6, :3] = -K * np.eye(3)
    a[3:6, 3:6] = -DAMP * np.eye(3)
    a[3:6, 6:] = np.diag(command) if model == "Vector" else np.asarray(command)[:, None]
    w = np.zeros((n, n))
    w[3:6, 3:6] = PROCESS * np.eye(3)
    exponential = expm(DT * np.block([[a, w], [np.zeros_like(a), -a.T]]))
    f = exponential[:n, :n]
    q = exponential[:n, n:] @ f.T
    q = (q + q.T) / 2
    if model == "Fixed":
        return f[:6, :6], q[:6, :6], f[:6, 6]
    return f, q, np.zeros(n)


def replay(
    model: Model,
    inputs: tuple[tuple[float, float, float], ...],
    readings: Array,
    sigma: float,
) -> Result:
    if len(inputs) != TRAIN + EVAL or readings.shape != (len(inputs), 3):
        raise ValueError("expected one complete three-dimensional bench run")
    order = {"Fixed": 6, "Scalar": 7, "Vector": 9}[model]
    mean = np.zeros(order)
    mean[6:] = 1
    covariance = np.diag([0.015**2] * 3 + [0.02**2] * 3 + [0.35**2] * (order - 6))
    r = sigma**2 * np.eye(3)
    priors, prior_covariances, innovations = [], [], []
    for k, command in enumerate(inputs):
        f, q, u = discrete(model, command)
        mean, covariance = f @ mean + u, f @ covariance @ f.T + q
        priors.append(mean[:3].copy())
        prior_covariances.append(covariance[:3, :3].copy())
        if k >= TRAIN:
            continue
        e, s = readings[k] - mean[:3], covariance[:3, :3] + r
        gain = np.linalg.solve(s, covariance[:3]).T
        innovations.append(float(e @ np.linalg.solve(s, e)) / 3)
        mean = mean + gain @ e
        j = np.eye(order)
        j[:, :3] -= gain
        covariance = j @ covariance @ j.T + gain @ r @ gain.T
        covariance = (covariance + covariance.T) / 2
        if k == TRAIN - 1:
            gains, sd = mean[6:].copy(), np.sqrt(np.diag(covariance)[6:])
    return Result(
        np.stack(priors), np.stack(prior_covariances), np.array(innovations), gains, sd
    )


def sensitivity_rank(inputs: tuple[tuple[float, float, float], ...]) -> int:
    """Rank of the position response to gain changes with zero initial state."""
    columns = [truth(inputs[:TRAIN], gain).reshape(-1) for gain in np.eye(3)]
    return int(np.linalg.matrix_rank(np.column_stack(columns)))


def run(out: Path, sigma: float, trials: int) -> None:
    out.mkdir(parents=True, exist_ok=True)
    intervals = []
    epochs = []
    boot = np.random.default_rng(20_003).integers(0, trials, size=(2000, trials))
    with (
        (out / "gain-summary.csv").open("w", newline="", encoding="utf-8") as fp,
        (out / "gain-trials.csv").open("w", newline="", encoding="utf-8") as tp,
    ):
        writer, trial_writer = csv.writer(fp), csv.writer(tp)
        writer.writerow(
            (
                "case",
                "model",
                "gain_sensitivity_rank",
                "trials",
                "holdout_rmse_m",
                "training_nis_per_dimension",
                "holdout_position_nees_per_dimension",
                "p50_sd_gx",
                "p50_sd_gy",
                "p50_sd_gz",
            )
        )
        trial_writer.writerow(
            (
                "case",
                "model",
                "seed",
                "holdout_mse_m2",
                "training_nis_per_dimension",
                "holdout_position_nees_per_dimension",
            )
        )
        for case in CASES:
            inputs = commands(case.train_axes)
            rank = sensitivity_rank(inputs)
            summaries = {model: [] for model in MODELS}
            errors = {model: [] for model in MODELS}
            spreads = {model: [] for model in MODELS}
            for seed in range(trials):
                rng = np.random.default_rng(seed)
                shared_offset = rng.normal(0, 0.05)
                center = np.array((1.2, 0.65, 1.5) if case.split_gains else (1.2,) * 3)
                gains = center + shared_offset
                positions = truth(inputs, gains)
                fixes = positions + rng.normal(0, sigma, positions.shape)
                for model in MODELS:
                    result = replay(model, inputs, fixes, sigma)
                    prior_error = result.prior_position - positions
                    held = prior_error[TRAIN:]
                    solved = np.linalg.solve(
                        result.prior_covariance[TRAIN:], held[..., None]
                    )
                    nees = np.sum(held * solved[..., 0], axis=1) / 3
                    squared = np.sum(prior_error**2, axis=-1)
                    errors[model].append(squared)
                    stat = (
                        float(squared[TRAIN:].mean()),
                        float(result.normalized_innovations.mean()),
                        float(nees.mean()),
                    )
                    summaries[model].append(stat)
                    spreads[model].append(result.gain_sd)
                    trial_writer.writerow((case.name, model, seed, *stat))
            for model in MODELS:
                mse, nis, nees = np.mean(summaries[model], axis=0)
                reported = np.median(spreads[model], axis=0).tolist()
                if model == "Scalar":
                    reported *= 3
                if model == "Fixed":
                    reported = ["", "", ""]
                writer.writerow(
                    (case.name, model, rank, trials, sqrt(mse), nis, nees, *reported)
                )
            scalar = np.array(summaries["Scalar"])[:, 0]
            vector = np.array(summaries["Vector"])[:, 0]
            # Pair resampled runs across models before differencing pooled RMSE.
            changes = np.sqrt(vector[boot].mean(axis=1)) - np.sqrt(
                scalar[boot].mean(axis=1)
            )
            lo, hi = np.quantile(changes, (0.025, 0.975))
            intervals.append(
                (
                    case.name,
                    sigma,
                    trials,
                    sqrt(vector.mean()) - sqrt(scalar.mean()),
                    lo,
                    hi,
                )
            )
            for model in MODELS:
                rmse = np.sqrt(np.mean(errors[model], axis=0))
                for step in range(TRAIN, TRAIN + EVAL):
                    epochs.append((case.name, model, (step + 1) * DT, rmse[step]))
            palette = ("#355b83", "#ab4b14", "#0e7564")
            times = tuple((k + 1) * DT for k in range(TRAIN, TRAIN + EVAL))
            draw_svg(
                out / f"{case.name}-holdout.svg",
                f"Open-loop position error: {case.name}",
                "No position updates after 30 s. Curves are RMSE across trials.",
                "Elapsed bench time (s)",
                "Prior position RMSE (m)",
                [
                    Curve(
                        model,
                        color,
                        times,
                        tuple(np.sqrt(np.mean(errors[model], axis=0)[TRAIN:])),
                    )
                    for model, color in zip(MODELS, palette, strict=True)
                ],
            )

    with (out / "gain-paired-intervals.csv").open(
        "w", newline="", encoding="utf-8"
    ) as fp:
        writer = csv.writer(fp)
        writer.writerow(
            (
                "case",
                "noise_sd_m",
                "trials",
                "vector_minus_scalar_rmse_m",
                "low_95",
                "high_95",
            )
        )
        writer.writerows(intervals)
    with (out / "gain-epochs.csv").open("w", newline="", encoding="utf-8") as fp:
        writer = csv.writer(fp)
        writer.writerow(("case", "model", "elapsed_s", "holdout_rmse_m"))
        writer.writerows(epochs)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--noise-m", type=float, default=0.06)
    parser.add_argument("--trials", type=int, default=64)
    args = parser.parse_args()
    if not 1 <= args.trials <= 256 or not 0.005 <= args.noise_m <= 1:
        parser.error(
            "use 1..256 trials and a position standard deviation in 0.005..1 m"
        )
    run(args.out, args.noise_m, args.trials)


if __name__ == "__main__":
    main()
