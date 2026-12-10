"""Compare three predictors on one synthetic bench; observations are position only."""

from __future__ import annotations

import argparse
from collections.abc import Callable
from dataclasses import dataclass
from itertools import repeat
from math import cos, exp, expm1, fsum, sin, sqrt
from pathlib import Path
from random import Random
from typing import Literal

from estimation_lab import Curve, draw_svg
from process_models_lab import damped_mean, damper, driven, spring
from wiener_lab import process_covariance, transition

Model = Literal["CWCV", "CWCA", "Scheduled bench"]
MODELS: tuple[Model, ...] = ("CWCV", "CWCA", "Scheduled bench")
INTENSITIES = (0.015, 0.06, 0.24, 0.96, 3.84, 15.36)
DT = 0.2
STEPS = 75
OMEGA = 1.0
DRAG = 0.8
DRIVE = 0.35
READOUT_SD = 0.30
R = READOUT_SD**2
Matrix = list[list[float]]
StepModel = Callable[[Model, int, float], tuple[Matrix, Matrix, list[float]]]


@dataclass(frozen=True)
class Fix:
    time_s: float
    position_m: float | None


@dataclass(frozen=True)
class Prediction:
    position_m: float
    variance_m2: float


def truth(*, drive_offset: float = 0.0) -> tuple[float, ...]:
    """Analytic bench motion in three segments, continuous in position and velocity."""
    p = v = 0.0
    values: list[float] = []
    for step in range(1, STEPS + 1):
        if step <= 25:
            u = DRIVE + drive_offset
            p, v = p + DT * v + u * DT**2 / 2, v + u * DT
        elif step <= 50:
            c, s = cos(OMEGA * DT), sin(OMEGA * DT)
            p, v = c * p + s / OMEGA * v, -OMEGA * s * p + c * v
        else:
            p, v = damped_mean(DT, DRAG, p, v, 0.0)
        values.append(p)
    return tuple(values)


def fixes(positions: tuple[float, ...], seed: int, *, gaps: bool) -> tuple[Fix, ...]:
    """Frozen input stream: consume every noise draw, including omitted fixes."""
    rng = Random(seed)
    stream = []
    for k, p in enumerate(positions, 1):
        observed = p + rng.gauss(0, READOUT_SD)
        omitted = gaps and (29 <= k <= 40 or 55 <= k <= 65)
        stream.append(Fix(k * DT, None if omitted else observed))
    return tuple(stream)


def dynamics(model: Model, k: int, q: float) -> tuple[Matrix, Matrix, list[float]]:
    """Known clock schedule is used only by the explicitly scheduled model."""
    if model == "CWCA":
        return transition(3, DT), process_covariance(3, DT, q, held=False), [0, 0, 0]
    if model == "CWCV":
        return transition(2, DT), process_covariance(2, DT, q, held=False), [0, 0]
    if k <= 25:
        f = transition(2, DT)
        pp, pv, vv = driven(DT, q)
        cmd = [DRIVE * DT**2 / 2, DRIVE * DT]
    elif k <= 50:
        c, s = cos(OMEGA * DT), sin(OMEGA * DT)
        f = [[c, s / OMEGA], [-OMEGA * s, c]]
        pp, pv, vv = spring(DT, OMEGA, q)
        cmd = [0, 0]
    else:
        f = [[1, -expm1(-DRAG * DT) / DRAG], [0, exp(-DRAG * DT)]]
        pp, pv, vv = damper(DT, DRAG, q)
        cmd = [0, 0]
    return f, [[pp, pv], [pv, vv]], cmd


def replay(
    model: Model,
    stream: tuple[Fix, ...],
    *,
    q: float = 0.06,
    start_step: int = 0,
    initial_position_m: float = 0.25,
    initial_position_variance_m2: float = 1.0,
    step_model: StepModel = dynamics,
) -> tuple[Prediction, ...]:
    """Record priors before each fix; start_step is the absolute initial time index."""
    if start_step < 0 or initial_position_variance_m2 <= 0:
        raise ValueError("invalid initial state or clock step")
    n = 3 if model == "CWCA" else 2
    x = [initial_position_m, *repeat(0.0, n - 1)]
    p = [[float(i == j) for j in range(n)] for i in range(n)]
    p[0][0] = initial_position_variance_m2
    out = []
    for k, fix in enumerate(stream, start_step + 1):
        if fix.time_s != k * DT:
            raise ValueError(
                "this teaching replay requires a uniform clock with explicit missing rows"
            )
        f, qmat, cmd = step_model(model, k, q)
        x = [cmd[i] + fsum(f[i][j] * x[j] for j in range(n)) for i in range(n)]
        fp = [
            [fsum(f[i][k] * p[k][j] for k in range(n)) for j in range(n)]
            for i in range(n)
        ]
        p = [
            [qmat[i][j] + fsum(fp[i][k] * f[j][k] for k in range(n)) for j in range(n)]
            for i in range(n)
        ]
        out.append(Prediction(x[0], p[0][0]))
        if fix.position_m is None:
            continue
        innovation = fix.position_m - x[0]
        variance = p[0][0] + R
        col = [row[0] for row in p]
        x = [x[i] + col[i] * innovation / variance for i in range(n)]
        p = [[p[i][j] - col[i] * col[j] / variance for j in range(n)] for i in range(n)]
    return tuple(out)


def scores(
    model: Model,
    *,
    gaps: bool,
    trials: int,
    drive_offset: float,
    q: float = 0.06,
    seed_base: int = 0,
) -> tuple[float, float, int]:
    """Finite-sample prior RMSE, fraction within ±2σ, and number scored."""
    positions = truth(drive_offset=drive_offset)
    squared, covered = [], 0
    for seed in range(seed_base, seed_base + trials):
        stream = fixes(positions, seed, gaps=gaps)
        for ref, fix, prediction in zip(
            positions, stream, replay(model, stream, q=q), strict=True
        ):
            if gaps and fix.position_m is not None:
                continue
            error = prediction.position_m - ref
            squared.append(error**2)
            covered += abs(error) <= 2 * sqrt(prediction.variance_m2)
    return sqrt(fsum(squared) / len(squared)), covered / len(squared), len(squared)


def tune(model: Model, seed_base: int = 10_000) -> float:
    """Choose intensity on eight separate regular-fix, nominal trials."""
    return min(
        INTENSITIES,
        key=lambda q: scores(
            model, gaps=False, trials=8, drive_offset=0, q=q, seed_base=seed_base
        )[0],
    )


def render(
    out: Path, *, seed: int, drive_offset: float, intensities: dict[Model, float]
) -> None:
    positions = truth(drive_offset=drive_offset)
    stream = fixes(positions, seed, gaps=True)
    times = tuple(f.time_s for f in stream)
    curves, variances = [], []
    for model, color in zip(MODELS, ("#0369a1", "#b45309", "#0f766e"), strict=True):
        prior = replay(model, stream, q=intensities[model])
        curves.append(
            Curve(
                model,
                color,
                times,
                tuple(
                    abs(x.position_m - ref)
                    for x, ref in zip(prior, positions, strict=True)
                ),
            )
        )
        variances.append(
            Curve(
                model,
                color,
                times,
                tuple(2 * sqrt(x.variance_m2) for x in prior),
            )
        )
    out.mkdir(parents=True, exist_ok=True)
    draw_svg(
        out / "bench-replay-error.svg",
        "Prediction error with gaps in the position fixes",
        "Drive to 5 s, spring to 10 s, damper after 10 s. Same fixes for all models.",
        "Time (s)",
        "Absolute prior error (m)",
        curves,
    )
    draw_svg(
        out / "bench-replay-uncertainty.svg",
        "Reported uncertainty before the next fix",
        "Compare against the error plot at the same time; these are model estimates.",
        "Time (s)",
        "Two prior standard deviations (m)",
        variances,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=731)
    parser.add_argument("--trials", type=int, default=32)
    parser.add_argument("--drive-offset", type=float, default=0)
    args = parser.parse_args()
    if not 1 <= args.trials <= 4096:
        parser.error("--trials must be 1–4096")
    if not -1 <= args.drive_offset <= 1:
        parser.error("--drive-offset must be between -1 and 1 m/s²")
    intensities = {model: tune(model) for model in MODELS}
    render(
        args.out,
        seed=args.seed,
        drive_offset=args.drive_offset,
        intensities=intensities,
    )
    for gaps in (False, True):
        print("Missing fixes only" if gaps else "Regular fixes, all prior predictions")
        for model in MODELS:
            rmse, coverage, count = scores(
                model,
                gaps=gaps,
                trials=args.trials,
                drive_offset=args.drive_offset,
                q=intensities[model],
            )
            print(
                f"{model:16} RMSE {rmse:.4f} m  within ±2σ {coverage:.1%}  n={count}  q={intensities[model]:g}"
            )


if __name__ == "__main__":
    main()
