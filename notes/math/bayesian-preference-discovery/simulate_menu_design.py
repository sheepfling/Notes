"""Exact three-bin Bayesian inference from one binary choice per person."""

from __future__ import annotations

import argparse
import math
import random
from pathlib import Path

TRUTH = (0.20, 0.65, 0.15)
SIZES = (12, 36, 100, 200)


def posterior_mean(
    low_yes: int, low_no: int, high_yes: int, high_no: int
) -> tuple[float, float, float]:
    """Integrate a Dirichlet(1, 1, 1) prior by expanding the likelihood."""
    if min(low_yes, low_no, high_yes, high_no) < 0:
        raise ValueError("counts must be nonnegative")
    n = low_yes + low_no + high_yes + high_no
    log_factorial = [math.lgamma(i + 1) for i in range(n + 1)]
    terms = []
    for k in range(low_yes + 1):
        log_c1 = log_factorial[low_yes] - log_factorial[k] - log_factorial[low_yes - k]
        for l in range(high_no + 1):
            log_c2 = log_factorial[high_no] - log_factorial[l] - log_factorial[high_no - l]
            counts = (low_no + l, k + high_no - l, high_yes + low_yes - k)
            log_weight = log_c1 + log_c2 + sum(log_factorial[a] for a in counts)
            terms.append((log_weight, counts))
    # The Dirichlet integral has the same denominator for every term.
    peak = max(log_weight for log_weight, _ in terms)
    weights = [math.exp(log_weight - peak) for log_weight, _ in terms]
    denom = math.fsum(weights) * (n + 3)
    return tuple(
        math.fsum(weight * (counts[j] + 1) for weight, (_, counts) in zip(weights, terms))
        / denom
        for j in range(3)
    )


def run(seed: int, replicates: int) -> list[tuple[int, float, float]]:
    """Return sample size and high-threshold prediction RMSE for each design."""
    if replicates < 1:
        raise ValueError("at least one replication is required")
    rng = random.Random(seed)
    output = []
    for n in SIZES:
        squares = ([], [])
        for _ in range(replicates):
            # The two designs share latent people, not choice outcomes.
            people = rng.choices(range(3), weights=TRUTH, k=n)
            low = sum(i >= 1 for i in people)
            paired_low = sum(i >= 1 for i in people[::2])
            paired_high = sum(i == 2 for i in people[1::2])
            single = posterior_mean(low, n - low, 0, 0)[2]
            varied = posterior_mean(
                paired_low, (n + 1) // 2 - paired_low, paired_high, n // 2 - paired_high
            )[2]
            squares[0].append((single - TRUTH[2]) ** 2)
            squares[1].append((varied - TRUTH[2]) ** 2)
        output.append((n, *(math.sqrt(math.fsum(s) / replicates) for s in squares)))
    return output


def plot_svg(rows: list[tuple[int, float, float]], path: Path) -> None:
    """Draw the simulation comparison without a plotting dependency."""
    xs = [85, 245, 405, 565]
    top, bottom = 72, 310

    def y(value: float) -> float:
        return bottom - value / 0.30 * (bottom - top)

    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 680 385" role="img" aria-labelledby="title desc">',
        '<title id="title">Learning a taste distribution by varying the menu</title>',
        '<desc id="desc">RMSE of high-threshold choice predictions. The single-menu '
        'line levels off near 25 percentage points as the varied-menu line approaches zero.</desc>',
        '<rect width="680" height="385" rx="12" fill="#f8fafc"/>',
        '<g font-family="system-ui, sans-serif" fill="#172033">',
        '<text x="30" y="32" font-size="22" font-weight="700">A hundred answers to the same question</text>',
        '<text x="30" y="53" font-size="14">High-threshold prediction error (RMSE, percentage points)</text>',
    ]
    for tick in range(0, 31, 5):
        pos = y(tick / 100)
        parts.extend((
            f'<path d="M85 {pos:.1f} H565" stroke="#d6dee8"/>',
            f'<text x="72" y="{pos + 4:.1f}" text-anchor="end" font-size="12">{tick}</text>',
        ))
    for x, (n, _, _) in zip(xs, rows):
        parts.append(f'<text x="{x}" y="332" text-anchor="middle" font-size="13">{n}</text>')
    parts.append('<text x="325" y="358" text-anchor="middle" font-size="14">Training choices per design</text>')
    for index, color, label in ((1, "#9a3412", "One menu"), (2, "#075985", "Varied menus")):
        pts = [(x, y(row[index])) for x, row in zip(xs, rows)]
        coords = " ".join(f"{x},{yy:.1f}" for x, yy in pts)
        parts.append(f'<polyline points="{coords}" fill="none" stroke="{color}" stroke-width="3"/>')
        for x, yy in pts:
            parts.append(f'<circle cx="{x}" cy="{yy:.1f}" r="4.5" fill="{color}"/>')
        parts.append(f'<text x="575" y="{pts[-1][1] + 4:.1f}" fill="{color}" font-size="14">{label}</text>')
    parts.append("</g></svg>")
    path.write_text("\n".join(parts) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=701)
    parser.add_argument("--replicates", type=int, default=240)
    parser.add_argument("--svg", type=Path)
    args = parser.parse_args()
    rows = run(args.seed, args.replicates)
    print("Choices | One menu | Varied menus (RMSE in percentage points)")
    for n, a, b in rows:
        print(f"{n:7d} | {100*a:8.2f} | {100*b:12.2f}")
    if args.svg is not None:
        plot_svg(rows, args.svg)


if __name__ == "__main__":
    main()
