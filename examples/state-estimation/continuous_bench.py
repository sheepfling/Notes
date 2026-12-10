"""A 36-second drive–spring–damper bench replay with shared position fixes."""

from __future__ import annotations

import argparse
import csv
from math import cos, exp, fsum, sin, sqrt
from pathlib import Path
from random import Random
from typing import Literal

from estimation_lab import Curve, draw_svg
from innovation_dashboard import PHASES, Diagnostic, dashboard, summarize
from position_fix_replay import (
    DRIVE,
    DT,
    INTENSITIES,
    MODELS,
    READOUT_SD,
    Fix,
    Matrix,
    Model,
    Prediction,
    R,
    dynamics,
    replay,
)

END_STEPS = (40, 120, 180)
TUNING_GRID = (*INTENSITIES, 61.44, 245.76, 983.04)
BOUNDARIES = (0.0, *(step * DT for step in END_STEPS))
GAPS = ((35, 49), (73, 86), (115, 130), (150, 163))
Protocol = Literal["carried", "windows"]
PROTOCOLS: tuple[Protocol, ...] = ("carried", "windows")


def phase(step: int) -> int:
    if not 1 <= step <= END_STEPS[-1]:
        raise ValueError("step outside the bench cycle")
    return next(i for i, end in enumerate(END_STEPS) if step <= end)


def reference() -> tuple[float, ...]:
    """Evaluate analytic segment solutions, with off-nominal bench parameters."""
    first, second, _ = BOUNDARIES[1:]
    # The true drive has a small unmodeled linear ramp in acceleration.
    jerk = 0.025
    p1 = DRIVE * first**2 / 2 + jerk * first**3 / 6
    v1 = DRIVE * first + jerk * first**2 / 2
    omega, damping = 0.94, 0.69

    def spring(t: float) -> tuple[float, float]:
        c, s = cos(omega * t), sin(omega * t)
        return p1 * c + v1 * s / omega, v1 * c - p1 * omega * s

    p2, v2 = spring(second - first)
    values = []
    for step in range(1, END_STEPS[-1] + 1):
        t = step * DT
        if t <= first:
            value = DRIVE * t**2 / 2 + jerk * t**3 / 6
        elif t <= second:
            value = spring(t - first)[0]
        else:
            value = p2 + v2 * (1 - exp(-damping * (t - second))) / damping
        values.append(value)
    return tuple(values)


def observations(
    positions: tuple[float, ...], seed: int, *, gaps: bool
) -> tuple[Fix, ...]:
    rng = Random(seed)
    result = []
    for k, p in enumerate(positions, 1):
        reading = rng.gauss(p, READOUT_SD)
        missing = gaps and any(lo <= k <= hi for lo, hi in GAPS)
        result.append(Fix(k * DT, None if missing else reading))
    return tuple(result)


def bench_step(model: Model, k: int, q: float) -> tuple[Matrix, Matrix, list[float]]:
    """Supply the same nominal drive to all lanes, even the kinematic ones."""
    segment = phase(k)
    f, covariance, _ = dynamics(model, (1, 26, 51)[segment], q)
    drive = DRIVE if segment == 0 else 0.0
    command = [drive * DT**2 / 2, drive * DT]
    if model == "CWCA":
        command.append(0.0)
    return f, covariance, command


def predictions(
    model: Model, stream: tuple[Fix, ...], q: float, protocol: Protocol
) -> tuple[Prediction, ...]:
    if len(stream) != END_STEPS[-1]:
        raise ValueError("supply the complete bench clock, including missing fixes")
    if protocol == "carried":
        return replay(model, stream, q=q, step_model=bench_step)
    if protocol != "windows":
        raise ValueError("unknown replay protocol")
    start, anchor = 0, 0.25
    result = []
    for end in END_STEPS:
        block = stream[start:end]
        result.extend(
            replay(
                model,
                block,
                q=q,
                start_step=start,
                initial_position_m=anchor,
                initial_position_variance_m2=1.0 if start == 0 else 25.0,
                step_model=bench_step,
            )
        )
        # No truth or future fixes at joins. Discard velocity and correlations;
        # an intentionally stale reading can make this reset control worse.
        anchor = next(
            (fix.position_m for fix in reversed(block) if fix.position_m is not None),
            anchor,
        )
        start = end
    return tuple(result)


def diagnostics(
    stream: tuple[Fix, ...],
    priors: tuple[Prediction, ...],
    positions: tuple[float, ...],
) -> tuple[Diagnostic, ...]:
    result = []
    for k, (fix, prior, ref) in enumerate(
        zip(stream, priors, positions, strict=True), 1
    ):
        residual = None if fix.position_m is None else fix.position_m - prior.position_m
        result.append(
            Diagnostic(
                fix.time_s,
                phase(k),
                prior.position_m - ref,
                residual,
                None if residual is None else residual / sqrt(prior.variance_m2 + R),
                sqrt(prior.variance_m2),
            )
        )
    return tuple(result)


def tune(positions: tuple[float, ...]) -> dict[Model, float]:
    # Separate noise seeds; the physical fixture is the same in both sets.
    streams = [
        observations(positions, seed, gaps=False) for seed in range(10000, 10008)
    ]

    def loss(model: Model, q: float) -> float:
        return fsum(
            (prior.position_m - ref) ** 2
            for stream in streams
            for prior, ref in zip(
                predictions(model, stream, q, "carried"), positions, strict=True
            )
        )

    return {model: min(TUNING_GRID, key=lambda q: loss(model, q)) for model in MODELS}


def run(out: Path, *, trials: int, seed: int) -> None:
    positions = reference()
    q = tune(positions)
    out.mkdir(parents=True, exist_ok=True)
    with (out / "continuous-bench-summary.csv").open(
        "w", newline="", encoding="utf-8"
    ) as fp:
        writer = csv.writer(fp)
        writer.writerow(
            (
                "protocol",
                "case",
                "model",
                "phase",
                "seconds",
                "intensity",
                "prediction_count",
                "innovation_count",
                "prior_rmse_m",
                "gap_prior_rmse_m",
                "prior_coverage_2sd",
                "mean_standardized",
                "mean_nis",
            )
        )
        for gaps in (False, True):
            streams = [observations(positions, k, gaps=gaps) for k in range(trials)]
            for protocol in PROTOCOLS:
                for model in MODELS:
                    bins: list[list[Diagnostic]] = [[], [], []]
                    for stream in streams:
                        priors = predictions(model, stream, q[model], protocol)
                        for row in diagnostics(stream, priors, positions):
                            bins[row.phase].append(row)
                    for i, rows in enumerate(bins):
                        count, fixes, rmse, mean, nis, _ = summarize(rows)
                        missed = [
                            row.error**2 for row in rows if row.innovation is None
                        ]
                        coverage = (
                            sum(abs(r.error) <= 2 * r.prior_sd for r in rows) / count
                        )
                        writer.writerow(
                            (
                                protocol,
                                "gaps" if gaps else "regular",
                                model,
                                PHASES[i],
                                BOUNDARIES[i + 1] - BOUNDARIES[i],
                                q[model],
                                count,
                                fixes,
                                f"{rmse:.6f}",
                                f"{sqrt(fsum(missed) / len(missed)):.6f}"
                                if missed
                                else "",
                                f"{coverage:.6f}",
                                f"{mean:.6f}",
                                f"{nis:.6f}",
                            )
                        )

    draw_svg(
        out / "continuous-bench-reference.svg",
        "One continuous bench motion",
        "Drive: 0–8 s. Spring: 8–24 s. Damper: 24–36 s.",
        "Elapsed time (s)",
        "Reference position (m)",
        [
            Curve(
                "Reference",
                "#0369a1",
                (0.0, *(k * DT for k in range(1, END_STEPS[-1] + 1))),
                (0.0, *positions),
            )
        ],
    )
    trace_stream = observations(positions, seed, gaps=True)
    traces = {
        (protocol, model): diagnostics(
            trace_stream,
            predictions(model, trace_stream, q[model], protocol),
            positions,
        )
        for protocol in PROTOCOLS
        for model in MODELS
    }
    with (out / "continuous-bench-trace.csv").open(
        "w", newline="", encoding="utf-8"
    ) as fp:
        writer = csv.writer(fp)
        writer.writerow(
            (
                "protocol",
                "model",
                "time_s",
                "phase",
                "reference_m",
                "fix_m",
                "prior_m",
                "prior_error_m",
                "prior_sd_m",
                "innovation_m",
                "standardized",
            )
        )
        for (protocol, model), trace in traces.items():
            for row, ref, fix in zip(trace, positions, trace_stream, strict=True):
                writer.writerow(
                    (
                        protocol,
                        model,
                        row.t,
                        PHASES[row.phase],
                        ref,
                        fix.position_m,
                        ref + row.error,
                        row.error,
                        row.prior_sd,
                        row.innovation,
                        row.standardized,
                    )
                )
    # Shared axis limits let the two protocols be compared without rescaling.
    all_rows = [row for trace in traces.values() for row in trace]
    scales = (
        1.1 * max(1.0, *(abs(row.error) for row in all_rows)),
        1.1
        * max(
            1.0,
            *(abs(row.innovation) for row in all_rows if row.innovation is not None),
        ),
        1.1
        * max(
            2.0,
            *(
                abs(row.standardized)
                for row in all_rows
                if row.standardized is not None
            ),
        ),
    )
    for protocol in PROTOCOLS:
        dashboard(
            out / f"continuous-bench-{protocol}.svg",
            {model: traces[protocol, model] for model in MODELS},
            gaps=True,
            scales=scales,
            boundaries=BOUNDARIES,
            title="Carried state" if protocol == "carried" else "Reset windows",
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--trials", type=int, default=64)
    parser.add_argument(
        "--seed", type=int, default=731, help="seed for the plotted trace"
    )
    args = parser.parse_args()
    if not 1 <= args.trials <= 4096:
        parser.error("--trials must be in 1..4096")
    run(args.out, trials=args.trials, seed=args.seed)


if __name__ == "__main__":
    main()
