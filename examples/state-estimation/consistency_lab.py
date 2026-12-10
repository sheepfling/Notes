"""Measure innovation structure and prior coverage on the existing synthetic bench."""

from __future__ import annotations

import argparse
import csv
from collections.abc import Sequence
from dataclasses import dataclass
from html import escape
from itertools import pairwise
from math import fsum, sqrt
from pathlib import Path
from random import Random
from statistics import NormalDist, quantiles

from estimation_lab import Curve, draw_svg
from innovation_dashboard import COLORS, PHASES, Diagnostic
from position_fix_replay import DT, MODELS, Model, fixes, truth, tune
from replay_protocols import PROTOCOLS, compare

Z95 = NormalDist().inv_cdf(0.975)
CONTROL = ((1, 1, 1, 1, -1, -1, -1, -1), (1, -1, 1, -1, 1, -1, 1, -1))
METRICS = ("mean_nis", "clock_lag1", "prior_coverage95", "prior_rmse_m")
# Preselected clocks: one per phase, latter two in missing-fix windows.
CLOCKS = (20, 35, 60)


@dataclass(frozen=True)
class Score:
    predictions: int
    observed: int
    pairs: int
    mean_nis: float
    lag1: float | None
    coverage: float
    mse: float

    def metrics(self) -> tuple[float | None, ...]:
        return self.mean_nis, self.lag1, self.coverage, self.mse


def lag_one(points: Sequence[tuple[int, float]]) -> tuple[float | None, int]:
    """Full observed-deviation denominator, adjacent clock ticks only."""
    if any(b <= a for (a, _), (b, _) in pairwise(points)):
        raise ValueError("points must be in strictly increasing clock order")
    pairs = [(a, b) for (i, a), (j, b) in pairwise(points) if j == i + 1]
    if not pairs:
        return None, 0
    mean = fsum(value for _, value in points) / len(points)
    energy = fsum((value - mean) ** 2 for _, value in points)
    return (
        fsum((a - mean) * (b - mean) for a, b in pairs) / energy if energy else None,
        len(pairs),
    )


def covered(point: Diagnostic) -> bool:
    return abs(point.error) <= Z95 * point.prior_sd


def score(rows: Sequence[Diagnostic]) -> Score:
    if not rows or any(row.phase != rows[0].phase for row in rows):
        raise ValueError("score one nonempty phase per trial and protocol")
    observed = [
        (round(row.t / DT), row.standardized)
        for row in rows
        if row.standardized is not None
    ]
    if not observed:
        raise ValueError("this comparison needs observed fixes in each phase")
    lag, pairs = lag_one(observed)
    n = len(rows)
    return Score(
        n,
        len(observed),
        pairs,
        fsum(value * value for _, value in observed) / len(observed),
        lag,
        sum(map(covered, rows)) / n,
        fsum(row.error**2 for row in rows) / n,
    )


def resamples(n: int, count: int, seed: int) -> list[list[int]]:
    rng = Random(seed)
    return [[rng.randrange(n) for _ in range(n)] for _ in range(count)]


def estimate(
    samples: Sequence[float],
    draws: Sequence[Sequence[int]],
    *,
    root: bool = False,
    paired: Sequence[float] | None = None,
) -> tuple[float, float, float]:
    """Percentile interval over whole trial indices; preserve pairs if supplied."""
    if len(samples) < 2 or len(draws) < 2:
        raise ValueError("interval needs at least two trials and bootstrap draws")
    if paired is not None and len(paired) != len(samples):
        raise ValueError("paired trials must align")

    def summary(indices: Sequence[int]) -> float:
        mean = fsum(samples[i] for i in indices) / len(indices)
        result = sqrt(mean) if root else mean
        if paired is None:
            return result
        other = fsum(paired[i] for i in indices) / len(indices)
        return result - (sqrt(other) if root else other)

    lo, *_, hi = quantiles(
        [summary(selection) for selection in draws], n=40, method="inclusive"
    )
    return summary(range(len(samples))), lo, hi


def wilson(success: int, n: int) -> tuple[float, float, float]:
    """Pointwise 95% Wilson interval for independent trials at one clock."""
    if not 0 <= success <= n or n == 0:
        raise ValueError("need successes between zero and a positive trial count")
    p, z2 = success / n, Z95**2
    center = (p + z2 / (2 * n)) / (1 + z2 / n)
    half = Z95 * sqrt(p * (1 - p) / n + z2 / (4 * n**2)) / (1 + z2 / n)
    return p, max(0.0, center - half), min(1.0, center + half)


def control_plots(out: Path) -> None:
    labels = ("Four then four", "Alternating")
    colors = COLORS[:2]
    draw_svg(
        out / "same-nis.svg",
        "Same mean NIS, different order",
        "Each trace has mean zero, mean NIS one, and no residuals outside two sigma.",
        "Clock tick",
        "Standardized innovation",
        [
            Curve(label, color, tuple(range(1, 9)), values)
            for label, color, values in zip(labels, colors, CONTROL, strict=True)
        ],
    )


def coverage_plot(
    path: Path,
    results: dict[tuple[int, Model, str], tuple[float, float, float]],
    trials: int,
) -> None:
    """Each panel is one separate fixed-clock query, with Wilson intervals."""
    width = 210
    height = 390
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 875 390" role="img">',
        "<title>Does prior uncertainty cover truth?</title>",
        (
            "<desc>Three fixed-clock coverage panels. Horizontal bars show pointwise "
            "95% Wilson intervals. Dashed vertical lines mark nominal 95% coverage.</desc>"
        ),
        f'<rect width="875" height="{height}" fill="#fff"/>',
        '<g font-family="system-ui,sans-serif" font-size="13" fill="#172033">',
    ]

    def text(x: float, y: float, label: str, attrs: str = "") -> None:
        svg.append(f'<text x="{x:g}" y="{y:g}" {attrs}>{escape(label)}</text>')

    text(
        32,
        39,
        "Does prior uncertainty cover truth?",
        'font-size="24" font-weight="700"',
    )
    text(
        32,
        61,
        f"Gapped bench · {trials} independent readout seeds per clock · pointwise 95% Wilson intervals",
    )
    for j, clock in enumerate(CLOCKS):
        x0 = 169 + 229 * j
        text(
            x0,
            100,
            f"{clock * DT:g} s · {'fix present' if j == 0 else 'fix missing'}",
            'font-weight="700"',
        )
        target = x0 + 0.95 * width
        svg.append(
            f'<path d="M{target:g} 112v191" stroke="#475569" stroke-dasharray="4 3"/>'
        )
        for mark in (0, 25, 50, 75, 100):
            sx = x0 + width * mark / 100
            svg.append(f'<path d="M{sx:g} 112v191" stroke="#d7deeb"/>')
            text(sx, 324, f"{mark}%", 'text-anchor="middle" font-size="11"')
        for i, (model, color) in enumerate(zip(MODELS, COLORS, strict=True)):
            for k, protocol in enumerate(PROTOCOLS):
                y = 128 + i * 65 + k * 25
                if j == 0:
                    text(
                        158,
                        y + 4,
                        f"{model} {'carry' if k == 0 else 'reset'}",
                        'text-anchor="end"',
                    )
                center, lo, hi = results[clock, model, protocol]
                sx, left, right = (x0 + width * q for q in (center, lo, hi))
                svg.append(
                    f'<path d="M{left:g} {y}H{right:g}" stroke="{color}" stroke-width="3"/>'
                )
                fill = color if k == 0 else "#fff"
                svg.append(
                    f'<circle cx="{sx:g}" cy="{y}" r="4" fill="{fill}" '
                    f'stroke="{color}" stroke-width="2"/>'
                )
    text(
        507,
        366,
        "Fraction of trials covering latent position · dashed = 95% target",
        'text-anchor="middle"',
    )
    svg.append("</g></svg>\n")
    path.write_text("\n".join(svg), encoding="utf-8")


def run(out: Path, *, trials: int = 128, bootstrap: int = 999, seed: int = 0) -> None:
    if not 2 <= trials <= 512 or not 0 <= seed <= 10_000 - trials:
        raise ValueError("need 2–512 trials and evaluation seeds within 0–9999")
    if not 99 <= bootstrap <= 4999:
        raise ValueError("need 99–4999 bootstrap draws")
    out.mkdir(parents=True, exist_ok=True)
    control_plots(out)
    ref = truth()
    tuning = {model: tune(model) for model in MODELS}
    draws = resamples(trials, bootstrap, 73_211)
    with (
        (out / "consistency.csv").open("w", encoding="utf-8", newline="") as f,
        (out / "paired-reset-minus-carry.csv").open(
            "w", encoding="utf-8", newline=""
        ) as p,
        (out / "fixed-clock-coverage.csv").open("w", encoding="utf-8", newline="") as c,
    ):
        scores, deltas, clocks = csv.writer(f), csv.writer(p), csv.writer(c)
        scores.writerow(
            (
                "mode",
                "model",
                "protocol",
                "phase",
                "metric",
                "trials",
                "predictions_per_trial",
                "fixes_per_trial",
                "pairs_per_trial",
                "estimate",
                "ci_low",
                "ci_high",
            )
        )
        deltas.writerow(
            (
                "mode",
                "model",
                "phase",
                "metric",
                "paired_trials",
                "reset_minus_carry",
                "ci_low",
                "ci_high",
            )
        )
        clocks.writerow(
            (
                "mode",
                "model",
                "protocol",
                "clock_s",
                "fix_present",
                "trials",
                "covered",
                "coverage",
                "wilson_low",
                "wilson_high",
            )
        )
        for gaps in (False, True):
            mode = "gaps" if gaps else "regular"
            streams = tuple(
                fixes(ref, k, gaps=gaps) for k in range(seed, seed + trials)
            )
            coverage: dict[tuple[int, Model, str], tuple[float, float, float]] = {}
            for model in MODELS:
                by_phase: list[tuple[list[Score], list[Score]]] = [
                    ([], []) for _ in PHASES
                ]
                clock_counts = [[0] * len(CLOCKS) for _ in PROTOCOLS]
                for stream in streams:
                    for j, trace in enumerate(
                        compare(model, stream, ref, q=tuning[model])
                    ):
                        by_clock = {round(row.t / DT): row for row in trace}
                        for i, clock in enumerate(CLOCKS):
                            clock_counts[j][i] += covered(by_clock[clock])
                        for i in range(len(PHASES)):
                            by_phase[i][j].append(
                                score([row for row in trace if row.phase == i])
                            )
                for j, protocol in enumerate(PROTOCOLS):
                    for clock, success in zip(CLOCKS, clock_counts[j], strict=True):
                        summary = wilson(success, trials)
                        coverage[clock, model, protocol] = summary
                        clocks.writerow(
                            (
                                mode,
                                model,
                                protocol,
                                f"{clock * DT:g}",
                                int(streams[0][clock - 1].position_m is not None),
                                trials,
                                success,
                                *summary,
                            )
                        )
                for phase, pair in zip(PHASES, by_phase, strict=True):
                    for i, metric in enumerate(METRICS):
                        paired_values = [
                            (a, b)
                            for carry, reset in zip(*pair, strict=True)
                            if (a := carry.metrics()[i]) is not None
                            and (b := reset.metrics()[i]) is not None
                        ]
                        if len(paired_values) != trials:
                            # Do not substitute zero or silently change trial cohort.
                            raise ValueError(
                                "fixed bench schedule has an unidentified metric"
                            )
                        carried, restarted = zip(*paired_values, strict=True)
                        for protocol, group, values in zip(
                            PROTOCOLS, pair, (carried, restarted), strict=True
                        ):
                            row = group[0]  # common deterministic masks on every trial
                            scores.writerow(
                                (
                                    mode,
                                    model,
                                    protocol,
                                    phase,
                                    metric,
                                    trials,
                                    row.predictions,
                                    row.observed,
                                    row.pairs,
                                    *estimate(values, draws, root=i == 3),
                                )
                            )
                        deltas.writerow(
                            (
                                mode,
                                model,
                                phase,
                                metric,
                                trials,
                                *estimate(
                                    restarted, draws, root=i == 3, paired=carried
                                ),
                            )
                        )
            if gaps:
                coverage_plot(out / "bench-fixed-clock-coverage.svg", coverage, trials)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--trials", default=128, type=int)
    parser.add_argument("--bootstrap", default=999, type=int)
    parser.add_argument("--seed", default=0, type=int)
    args = parser.parse_args()
    try:
        run(args.out, trials=args.trials, bootstrap=args.bootstrap, seed=args.seed)
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
