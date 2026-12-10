"""Continuous covariance and static coefficient inference on a 3D spring bench."""

from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
from itertools import product
from pathlib import Path
from typing import Final, Literal

import numpy as np
from estimation_lab import Curve, draw_svg
from numpy.typing import NDArray
from scipy.integrate import solve_ivp

Array = NDArray[np.float64]
Model = Literal["Linear", "Scalar", "Vector"]
MODELS: Final[tuple[Model, ...]] = ("Linear", "Scalar", "Vector")
DT: Final = 0.2
TRAIN: Final = 80
STEPS: Final = 120
SPRING: Final = 1.35
DAMPER: Final = 0.75
ACCELERATION_INTENSITY: Final = 8e-5


@dataclass(frozen=True)
class Trace:
    prior: Array
    covariance: Array
    nis: Array


def drift_and_jacobian(x: Array, command: Array, mapping: Array) -> tuple[Array, Array]:
    """Lab displacement, velocity, and zero, one, or three stiffness states."""
    p, v = x[:3], x[3:6]
    stiffness = mapping @ x[6:]
    derivative = np.zeros_like(x)
    derivative[:3] = v
    derivative[3:6] = command - SPRING * p - DAMPER * v - stiffness * p**3
    a = np.zeros((len(x), len(x)))
    a[:3, 3:6] = np.eye(3)
    a[3:6, :3] = -np.diag(SPRING + 3 * stiffness * p**2)
    a[3:6, 3:6] = -DAMPER * np.eye(3)
    a[3:6, 6:] = -(p**3)[:, None] * mapping
    return derivative, a


def prediction_step(
    x: Array, command: Array, mapping: Array, dt: float = DT, *, substeps: int = 4
) -> tuple[Array, Array, Array]:
    """Integrate the mean, local transition, and added covariance separately."""
    size = len(x)
    w = np.zeros((size, size))
    w[3:6, 3:6] = ACCELERATION_INTENSITY * np.eye(3)
    packed = np.concatenate((x, np.eye(size).ravel(), np.zeros(size**2)))

    def rhs(state: Array) -> Array:
        f, a = drift_and_jacobian(state[:size], command, mapping)
        phi, q = state[size:].reshape(2, size, size)
        aq = a @ q
        return np.concatenate((f, (a @ phi).ravel(), (aq + aq.T + w).ravel()))

    h = dt / substeps
    for _ in range(substeps):
        a = rhs(packed)
        b = rhs(packed + h * a / 2)
        c = rhs(packed + h * b / 2)
        d = rhs(packed + h * c)
        packed = packed + (h / 6) * (a + 2 * b + 2 * c + d)
    phi, q = packed[size:].reshape(2, size, size)
    return packed[:size], phi, (q + q.T) / 2


def inputs() -> Array:
    commands = np.array(
        [
            [2.0, 1.15, -1.75],
            [-1.15, 1.85, 0.5],
            [0.75, -1.8, 1.55],
            [-1.65, -0.5, -1.3],
        ]
    )
    return commands[(np.arange(STEPS) // 8) % len(commands)]


def reference(commands: Array, stiffness: Array) -> Array:
    """Independent adaptive integration, with no calls to the filter integrator."""
    x = np.zeros(6)
    positions = []

    def rhs(_t: float, state: Array, u: Array) -> Array:
        p, v = state[:3], state[3:]
        acceleration = u - SPRING * p - DAMPER * v - stiffness * p**3
        return np.r_[v, acceleration]

    for u in commands:
        solved = solve_ivp(rhs, (0, DT), x, rtol=2e-10, atol=1e-12, args=(u,))
        if not solved.success:
            raise RuntimeError(solved.message)
        x = solved.y[:, -1]
        positions.append(x[:3].copy())
    return np.stack(positions)


def replay(model: Model, commands: Array, fixes: Array, sigma: float) -> Trace:
    mapping = {
        "Linear": np.zeros((3, 0)),
        "Scalar": np.ones((3, 1)),
        "Vector": np.eye(3),
    }[model]
    n = mapping.shape[1]
    x = np.r_[np.zeros(6), np.full(n, 0.7)]
    p = np.diag([0.01**2] * 3 + [0.02**2] * 3 + [0.5**2] * n)
    r = (sigma**2) * np.eye(3)
    prior, covariances, nis = [], [], []
    for k, u in enumerate(commands):
        x, phi, q = prediction_step(x, u, mapping)
        p = phi @ p @ phi.T + q
        prior.append(x[:3].copy())
        covariances.append(p[:3, :3].copy())
        if k >= TRAIN:
            continue
        innovation = fixes[k] - x[:3]
        s = p[:3, :3] + r
        gain = np.linalg.solve(s, p[:3]).T
        nis.append(float(innovation @ np.linalg.solve(s, innovation) / 3))
        x = x + gain @ innovation
        j = np.eye(len(x))
        j[:, :3] -= gain
        p = j @ p @ j.T + gain @ r @ gain.T
        p = (p + p.T) / 2
    return Trace(np.stack(prior), np.stack(covariances), np.array(nis))


def run(out: Path, trials: int) -> None:
    out.mkdir(parents=True, exist_ok=True)
    commands = inputs()
    times = tuple((k + 1) * DT for k in range(TRAIN, STEPS))
    with (out / "nonlinear-spring-summary.csv").open(
        "w", newline="", encoding="utf-8"
    ) as fp:
        writer = csv.writer(fp)
        writer.writerow(
            (
                "case",
                "noise_m",
                "trials",
                "model",
                "holdout_rmse_m",
                "training_nis_per_dimension",
                "holdout_position_nees_per_dimension",
            )
        )
        for case, sigma in product(("shared", "split"), (0.025, 0.075)):
            errors = {model: [] for model in MODELS}
            diagnostics = {model: [] for model in MODELS}
            for seed in range(trials):
                rng = np.random.default_rng(seed)
                nominal = np.array([0.3, 1.1, 1.7] if case == "split" else [0.8] * 3)
                truth = reference(commands, nominal + rng.uniform(-0.04, 0.04))
                fixes = truth + rng.normal(0, sigma, truth.shape)
                for model in MODELS:
                    trace = replay(model, commands, fixes, sigma)
                    err = trace.prior[TRAIN:] - truth[TRAIN:]
                    nees = (
                        np.sum(
                            err
                            * np.linalg.solve(trace.covariance[TRAIN:], err[..., None])[
                                ..., 0
                            ],
                            axis=1,
                        )
                        / 3
                    )
                    errors[model].append(np.sum(err**2, axis=1))
                    diagnostics[model].append((trace.nis.mean(), nees.mean()))
            for model in MODELS:
                writer.writerow(
                    (
                        case,
                        sigma,
                        trials,
                        model,
                        np.sqrt(np.mean(errors[model])),
                        *np.mean(diagnostics[model], axis=0),
                    )
                )
            draw_svg(
                out / f"nonlinear-{case}-{sigma:g}.svg",
                f"Nonlinear stiffness holdout: {case} coefficients",
                f"Readout standard deviation {sigma:g} m. No updates after 16 s.",
                "Elapsed bench time (s)",
                "Position RMSE (m)",
                [
                    Curve(
                        name,
                        color,
                        times,
                        tuple(np.sqrt(np.mean(errors[name], axis=0))),
                    )
                    for name, color in zip(
                        MODELS, ("#315b88", "#a35229", "#137468"), strict=True
                    )
                ],
            )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--trials", type=int, default=24)
    args = parser.parse_args()
    if not 1 <= args.trials <= 128:
        parser.error("use 1..128 trials")
    run(args.out, args.trials)


if __name__ == "__main__":
    main()
