"""Phase diagnostics for the synthetic position-only bench replay."""

from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
from html import escape
from itertools import pairwise
from math import fsum, sqrt
from pathlib import Path

from position_fix_replay import (
    DT,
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

PHASES = ("Driven stage", "Free spring", "Damped return")
COLORS = ("#0369a1", "#b45309", "#0f766e")


@dataclass(frozen=True)
class Diagnostic:
    t: float
    phase: int
    error: float
    innovation: float | None
    standardized: float | None
    prior_sd: float


def diagnostic(index: int, fix: Fix, prior: Prediction, ref: float) -> Diagnostic:
    """Observed minus predicted and its scale; truth is used only for errors."""
    phase = index // 25
    if not 0 <= phase < len(PHASES):
        raise ValueError("sample index outside the bench schedule")
    innovation = None if fix.position_m is None else fix.position_m - prior.position_m
    standardized = (
        None if innovation is None else innovation / sqrt(prior.variance_m2 + R)
    )
    return Diagnostic(
        fix.time_s,
        phase,
        prior.position_m - ref,
        innovation,
        standardized,
        sqrt(prior.variance_m2),
    )


def history(model: Model, *, seed: int, gaps: bool, q: float) -> tuple[Diagnostic, ...]:
    reference = truth()
    stream = fixes(reference, seed, gaps=gaps)
    return tuple(
        diagnostic(i, fix, prior, ref)
        for i, (fix, prior, ref) in enumerate(
            zip(stream, replay(model, stream, q=q), reference, strict=True)
        )
    )


def summarize(values: list[Diagnostic]) -> tuple[int, int, float, float, float, float]:
    obs = [row.standardized for row in values if row.standardized is not None]
    if not values or not obs:
        raise ValueError("need at least one prediction and one observed innovation")
    return (
        len(values),
        len(obs),
        sqrt(fsum(row.error**2 for row in values) / len(values)),
        fsum(obs) / len(obs),
        fsum(e**2 for e in obs) / len(obs),
        sum(abs(e) > 2 for e in obs) / len(obs),
    )


def dashboard(
    path: Path,
    groups: dict[Model, tuple[Diagnostic, ...]],
    *,
    gaps: bool,
    scales: tuple[float, float, float],
    boundaries: tuple[float, ...] = (0, 5, 10, 15),
    title: str | None = None,
) -> None:
    if title is None:
        title = "Position-fix gaps" if gaps else "Regular position fixes"
    left, width = 100, 825
    first, stride, height = 116, 142, 108
    xmax = boundaries[-1]
    if (
        len(boundaries) != len(PHASES) + 1
        or boundaries[0] != 0
        or any(b <= a for a, b in pairwise(boundaries))
        or any(trace[-1].t != xmax for trace in groups.values())
    ):
        raise ValueError("phase boundaries must span the replay clock")
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="970" height="593" viewBox="0 0 970 593" role="img">',
        f"<title>{title}: three-phase bench diagnostics</title>",
        "<desc>Three rows show signed prior error, raw innovation and standardized innovation. Shaded gray bands mark fixes that are unavailable.</desc>",
        '<rect width="970" height="593" fill="#ffffff"/>',
        '<g font-family="system-ui,sans-serif" font-size="13" fill="#172033">',
    ]

    def text(x: float, y: float, message: str, attributes: str = "") -> None:
        parts.append(
            f'<text x="{x:.2f}" y="{y:.2f}" {attributes}>{escape(message)}</text>'
        )

    def xpos(t: float) -> float:
        return left + width * t / xmax

    text(
        34,
        36,
        f"{title}: three-phase bench diagnostics",
        'font-size="24" font-weight="700"',
    )
    text(
        34,
        61,
        "Same seeded stream for all models. Gray bands mark missing fixes; dots mark observed innovations.",
    )
    for i, label in enumerate(PHASES):
        text(
            xpos((boundaries[i] + boundaries[i + 1]) / 2),
            95,
            label,
            'text-anchor="middle" font-weight="700"',
        )
    seed_group = next(iter(groups.values()))

    for panel, (label, limit) in enumerate(
        zip(("Prior error", "Innovation", "Scaled"), scales, strict=True)
    ):
        top = first + panel * stride

        def ypos(y: float, top: int = top, limit: float = limit) -> float:
            return top + height * (limit - y) / (2 * limit)

        text(14, top - 1, label, 'font-weight="700" font-size="12"')
        text(14, top + 24, "m" if panel < 2 else "dimensionless", 'font-size="10"')
        for i, tint in enumerate(("#e9f4fb", "#eaf8f4", "#fff3e4")):
            begin = xpos(boundaries[i])
            span = xpos(boundaries[i + 1]) - begin
            parts.append(
                f'<rect x="{begin:.2f}" y="{top}" width="{span:.12g}" height="{height}" fill="{tint}"/>'
            )
        for row in seed_group:
            if row.innovation is None:
                begin = xpos(row.t - DT / 2)
                parts.append(
                    f'<rect x="{begin:.2f}" y="{top}" width="{width * DT / xmax:.6f}" height="{height}" fill="#c2ccda"/>'
                )
        for y in (-limit, -limit / 2, 0.0, limit / 2, limit):
            sy = ypos(y)
            text(left - 7, sy + 4, f"{y:.2g}", 'text-anchor="end" font-size="10"')
            parts.append(
                f'<path d="M{left} {sy:.2f}h{width}" stroke="#a8b5c6" stroke-width="{1.0 if y == 0 else 0.45}"/>'
            )
        if panel == 2:
            for threshold in (-2, 2):
                parts.append(
                    f'<path d="M{left} {ypos(threshold):.2f}h{width}" stroke="#64748b" stroke-dasharray="5 4"/>'
                )
        for model, color in zip(MODELS, COLORS, strict=True):
            trace = groups[model]
            if panel == 0:
                points = " ".join(
                    f"{xpos(row.t):.2f},{ypos(row.error):.2f}" for row in trace
                )
                parts.append(
                    f'<polyline points="{points}" stroke="{color}" fill="none" stroke-width="2"/>'
                )
            else:
                for row in trace:
                    value = row.innovation if panel == 1 else row.standardized
                    if value is not None:
                        parts.append(
                            f'<circle cx="{xpos(row.t):.2f}" cy="{ypos(value):.2f}" r="2.4" fill="{color}" fill-opacity=".78"/>'
                        )
        for t in boundaries:
            sx = xpos(t)
            parts.append(
                f'<path d="M{sx:.2f} {top}v{height}" stroke="#64748b" stroke-width=".55"/>'
            )
            text(
                sx, top + height + 17, f"{t:g} s", 'text-anchor="middle" font-size="11"'
            )
    for i, (model, color) in enumerate(zip(MODELS, COLORS, strict=True)):
        x = 130 + 220 * i
        parts.append(f'<circle cx="{x}" cy="562" r="5" fill="{color}"/>')
        text(x + 12, 567, model)
    parts.append("</g></svg>\n")
    path.write_text("\n".join(parts), encoding="utf-8")


def run(out: Path, *, seed: int, trials: int) -> None:
    q = {model: tune(model) for model in MODELS}
    cases = {
        gaps: {
            model: history(model, seed=seed, gaps=gaps, q=q[model]) for model in MODELS
        }
        for gaps in (False, True)
    }
    all_rows = [
        row for group in cases.values() for trace in group.values() for row in trace
    ]
    scales = (
        1.1 * max(1.0, max(abs(r.error) for r in all_rows)),
        1.1
        * max(
            1.0, max(abs(r.innovation) for r in all_rows if r.innovation is not None)
        ),
        1.1
        * max(
            2.0,
            max(abs(r.standardized) for r in all_rows if r.standardized is not None),
        ),
    )
    out.mkdir(parents=True, exist_ok=True)
    for gaps, groups in cases.items():
        suffix = "gaps" if gaps else "regular"
        dashboard(
            out / f"bench-innovation-{suffix}.svg", groups, gaps=gaps, scales=scales
        )
    with (out / "phase-diagnostics.csv").open(
        "w", encoding="utf-8", newline=""
    ) as stream:
        writer = csv.writer(stream)
        writer.writerow(
            (
                "mode",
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
            for model in MODELS:
                samples = [[], [], []]
                for sample_seed in range(trials):
                    for row in history(model, seed=sample_seed, gaps=gaps, q=q[model]):
                        samples[row.phase].append(row)
                for label, sample in zip(PHASES, samples, strict=True):
                    count, observed, *scores = summarize(sample)
                    writer.writerow(
                        (
                            "gaps" if gaps else "regular",
                            model,
                            label,
                            count,
                            observed,
                            *(f"{s:.6f}" for s in scores),
                        )
                    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=731)
    parser.add_argument("--trials", type=int, default=32)
    args = parser.parse_args()
    if not 1 <= args.trials <= 4096:
        parser.error("--trials must be 1–4096")
    run(args.out, seed=args.seed, trials=args.trials)
