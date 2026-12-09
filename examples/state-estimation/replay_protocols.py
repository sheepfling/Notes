"""Compare separate-window resets with continuous state on a synthetic lab fixture."""

from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from math import fsum, sqrt
from pathlib import Path

from estimation_lab import Curve, draw_svg
from innovation_dashboard import COLORS, PHASES, Diagnostic, diagnostic, summarize
from position_fix_replay import (
    MODELS,
    Fix,
    Model,
    Prediction,
    R,
    fixes,
    replay,
    truth,
    tune,
)

WINDOW = 25
PROTOCOLS = ("continuous", "independent")


def independent(
    model: Model, stream: tuple[Fix, ...], *, q: float
) -> tuple[Prediction | None, ...]:
    """Reinitialize at each window's first observed fix, never on truth."""
    out: list[Prediction | None] = [None] * len(stream)
    for start in range(0, len(stream), WINDOW):
        end = min(start + WINDOW, len(stream))
        for i in range(start, end):
            observed = stream[i].position_m
            if observed is not None:
                out[i + 1 : end] = replay(
                    model,
                    stream[i + 1 : end],
                    q=q,
                    start_step=i + 1,
                    initial_position_m=observed,
                    initial_position_variance_m2=R,
                )
                break
    return tuple(out)


def compare(
    model: Model, stream: tuple[Fix, ...], reference: tuple[float, ...], *, q: float
) -> tuple[tuple[Diagnostic, ...], tuple[Diagnostic, ...]]:
    """Compare on the common set of predicted rows, excluding reset primers."""
    resets = independent(model, stream, q=q)
    continuous = replay(model, stream, q=q)
    carried: list[Diagnostic] = []
    restarted: list[Diagnostic] = []
    for i, (fix, ref, prior, reset) in enumerate(
        zip(stream, reference, continuous, resets, strict=True)
    ):
        if reset is not None:
            carried.append(diagnostic(i, fix, prior, ref))
            restarted.append(diagnostic(i, fix, reset, ref))
    return tuple(carried), tuple(restarted)


def run(out: Path, *, trials: int = 32, seed: int = 0) -> None:
    if not 1 <= trials <= 4096 or not 0 <= seed < 10_000 or seed + trials > 10_000:
        raise ValueError("evaluation seeds must be 0–9999, with 1–4096 trials")
    out.mkdir(parents=True, exist_ok=True)
    reference = truth()
    intensity = {model: tune(model) for model in MODELS}
    with (out / "phase-protocols.csv").open(
        "w", encoding="utf-8", newline=""
    ) as stream:
        writer = csv.writer(stream)
        writer.writerow(
            (
                "observations",
                "protocol",
                "model",
                "phase",
                "prediction_count",
                "innovation_count",
                "prior_rmse_m",
                "mean_standardized",
                "mean_nis",
                "fraction_outside_2sigma",
            )
        )
        for gaps in (False, True):
            mode = "gaps" if gaps else "regular"
            curves: dict[int, list[Curve]] = defaultdict(list)
            # Reuse the same exact measurement streams for every model.
            datasets = tuple(
                fixes(reference, k, gaps=gaps) for k in range(seed, seed + trials)
            )
            for model, color in zip(MODELS, COLORS, strict=True):
                gathered: dict[tuple[str, int], list[Diagnostic]] = defaultdict(list)
                for fixes_ in datasets:
                    for protocol, trace in zip(
                        PROTOCOLS,
                        compare(model, fixes_, reference, q=intensity[model]),
                        strict=True,
                    ):
                        for point in trace:
                            gathered[protocol, point.phase].append(point)
                for protocol in PROTOCOLS:
                    for phase, label in enumerate(PHASES):
                        points = gathered[protocol, phase]
                        n, measured, rmse, bias, nis, outside = summarize(points)
                        writer.writerow(
                            (
                                mode,
                                protocol,
                                model,
                                label,
                                n,
                                measured,
                                *(f"{v:.8g}" for v in (rmse, bias, nis, outside)),
                            )
                        )
                        if gaps:
                            by_time: dict[float, list[float]] = defaultdict(list)
                            for point in points:
                                by_time[point.t].append(point.error**2)
                            times = tuple(sorted(by_time))
                            curves[phase].append(
                                Curve(
                                    f"{model} {'carry' if protocol == 'continuous' else 'reset'}",
                                    color,
                                    times,
                                    tuple(
                                        sqrt(fsum(by_time[t]) / len(by_time[t]))
                                        for t in times
                                    ),
                                    "" if protocol == "continuous" else "6 4",
                                )
                            )
            if gaps:
                for phase, label in enumerate(PHASES):
                    draw_svg(
                        out / f"bench-replay-protocol-{phase + 1}.svg",
                        f"Carry or reset? {label}",
                        "Synthetic bench only. Dashed: independent window. Solid: continuous state.",
                        "Bench clock (seconds)",
                        "Prior position RMSE (m)",
                        curves[phase],
                    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--trials", type=int, default=32)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()
    try:
        run(args.out, trials=args.trials, seed=args.seed)
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
