"""Position-only Kalman estimates for a synthetic linear motion stage."""

from __future__ import annotations

import argparse
from math import factorial, isfinite, sqrt
from pathlib import Path
from random import Random

from estimation_lab import Curve, draw_svg


def transition(order: int, t: float) -> list[list[float]]:
    """Integrate the deterministic chain [p, v] or [p, v, a]."""
    return [
        [t ** (j - i) / factorial(j - i) if j >= i else 0.0 for j in range(order)]
        for i in range(order)
    ]


def process_covariance(
    order: int, t: float, intensity: float, *, held: bool
) -> list[list[float]]:
    """Match the highest-state increment variance q*t in both models."""
    if order not in (2, 3):
        raise ValueError(
            "order must be 2 (position, velocity) or 3 (plus acceleration)"
        )
    if not isfinite(t) or t < 0 or not isfinite(intensity) or intensity < 0:
        raise ValueError("time and intensity must be finite and nonnegative")
    result = []
    for i in range(order):
        row = []
        for j in range(order):
            a, b = order - 1 - i, order - 1 - j
            denominator = factorial(a) * factorial(b)
            if held:
                denominator *= (a + 1) * (b + 1)
            else:
                denominator *= a + b + 1
            row.append(intensity * t ** (a + b + 1) / denominator)
        result.append(row)
    return result


def replay(
    order: int,
    times: tuple[float, ...],
    readings: tuple[float, ...],
    *,
    held: bool,
    drive: tuple[float, ...] | None = None,
) -> tuple[tuple[float, ...], tuple[float, ...]]:
    """Return position estimates and posterior standard deviations."""
    state = [0.0] * order
    cov = [[float(i == j) for j in range(order)] for i in range(order)]
    means, sigmas = [], []
    previous = 0.0
    r = 0.09  # Measurement variance in square metres.
    commands = drive if drive is not None else (0.0,) * len(times)
    for time, reading, command in zip(times, readings, commands, strict=True):
        dt = time - previous
        f = transition(order, dt)
        q = process_covariance(order, dt, 0.04, held=held)
        state = [sum(a * b for a, b in zip(row, state, strict=True)) for row in f]
        # The known drive is acceleration, separate from any state acceleration bias.
        state[0] += 0.5 * command * dt**2
        state[1] += command * dt
        fp = [
            [sum(f[i][k] * cov[k][j] for k in range(order)) for j in range(order)]
            for i in range(order)
        ]
        pred = [
            [
                q[i][j] + sum(fp[i][k] * f[j][k] for k in range(order))
                for j in range(order)
            ]
            for i in range(order)
        ]
        s = pred[0][0] + r
        gain = [row[0] / s for row in pred]
        innovation = reading - state[0]
        state = [x + k * innovation for x, k in zip(state, gain, strict=True)]
        # Scalar measurement Schur complement: P - P[:,0] P[0,:] / S.
        cov = [
            [pred[i][j] - pred[i][0] * pred[j][0] / s for j in range(order)]
            for i in range(order)
        ]
        means.append(state[0])
        sigmas.append(sqrt(cov[0][0]))
        previous = time
    return tuple(means), tuple(sigmas)


def run(out: Path, gap: float) -> dict[str, float]:
    """Plot estimates of the same synthetic run, with a missing-data gap."""
    if not isfinite(gap) or not 0 < gap <= 10:
        raise ValueError("gap must be greater than zero and at most 10 seconds")
    times = (0.0, 0.4, 0.9, 1.3, 2.0) + tuple(
        2.0 + gap + step * 0.5 for step in range(12)
    )
    truth = tuple(0.5 * t + 0.15 * max(0.0, t - 1.0) ** 2 for t in times)
    rng = Random(731)
    readings = tuple(x + 0.3 * rng.gauss(0, 1) for x in truth)
    paths = [Curve("Synthetic truth", "#334155", times, truth)]
    sigmas, rmses = [], {}
    for order, family, colors in (
        (2, "CV", ("#0369a1", "#0f766e")),
        (3, "CA", ("#b45309", "#be185d")),
    ):
        for held, color in zip((False, True), colors, strict=True):
            label = family + (" held" if held else " Wiener")
            means, sigma = replay(order, times, readings, held=held)
            dash = "5 4" if held else ""
            paths.append(Curve(label, color, times, means, dash))
            sigmas.append(Curve(label, color, times, sigma, dash))
            rmses[label] = sqrt(
                sum((x - y) ** 2 for x, y in zip(truth, means, strict=True))
                / len(times)
            )
    out.mkdir(parents=True, exist_ok=True)
    draw_svg(
        out / "stage-estimates.svg",
        "Estimating a moving lab stage",
        "Every filter sees the same noisy position readings.",
        "Time (s)",
        "Position (m)",
        paths,
    )
    draw_svg(
        out / "stage-uncertainty.svg",
        "How uncertain is the fitted position?",
        "Posterior values at reading times; lines only connect samples.",
        "Time (s)",
        "Position σ (m)",
        sigmas,
    )
    return rmses


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--gap", type=float, default=2.5)
    args = parser.parse_args()
    try:
        results = run(args.out, args.gap)
    except ValueError as exc:
        parser.error(str(exc))
    for label, error in results.items():
        print(f"{label:10}  position RMSE = {error:.4f} m")


if __name__ == "__main__":
    main()
