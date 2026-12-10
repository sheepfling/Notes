"""Small synthetic estimation experiments; no scientific dependencies."""

from __future__ import annotations

import argparse
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from html import escape
from math import exp, expm1, fsum, isfinite, pi, sqrt
from pathlib import Path


@dataclass(frozen=True)
class Rule:
    """Nodes and weights for an expectation under a standard normal."""

    nodes: tuple[float, ...]
    weights: tuple[float, ...]

    def mean(self, function: Callable[[float], float]) -> float:
        return fsum(
            w * function(x) for x, w in zip(self.nodes, self.weights, strict=True)
        )

    def moments(self, function: Callable[[float], float]) -> tuple[float, float]:
        mean = self.mean(function)
        return mean, self.mean(lambda x: (function(x) - mean) ** 2)


TWO_POINT = Rule((-1.0, 1.0), (0.5, 0.5))
HERMITE = Rule((-sqrt(3.0), 0.0, sqrt(3.0)), (1 / 6, 2 / 3, 1 / 6))


def variance_comparison(beta: float, noise_variance: float) -> dict[str, float]:
    """Innovation variances for h(u,v)=u²+(1+beta*u)*v, independent N(0,1)."""
    if not isfinite(beta) or not isfinite(noise_variance) or noise_variance < 0.0:
        raise ValueError("need finite beta and finite nonnegative noise variance")

    def h(u: float, v: float) -> float:
        return u * u + (1.0 + beta * u) * v

    a = sqrt(2.0)
    axis_values = (h(-a, 0), h(a, 0), h(0, -a), h(0, a))
    axis_mean = fsum(axis_values) / 4.0
    axis_var = fsum((value - axis_mean) ** 2 for value in axis_values) / 4.0

    def hybrid(rule: Rule, *, frozen: bool = False) -> float:
        # Var(Y) = Var(E[Y|U]) + E[Var(Y|U)].
        _, between = rule.moments(lambda u: u * u)
        within = 1.0 if frozen else rule.mean(lambda u: (1.0 + beta * u) ** 2)
        return between + within + noise_variance

    return {
        "Exact moments": 3.0 + beta * beta + noise_variance,
        "Full axis cubature": axis_var + noise_variance,
        "Conditional, two nodes": hybrid(TWO_POINT),
        "Frozen coefficient, Hermite": hybrid(HERMITE, frozen=True),
        "Conditional, Hermite": hybrid(HERMITE),
    }


def bias_update(reading: float, noise_variance: float) -> tuple[float, float, float]:
    """Posterior temperature mean, bias mean, and cross-covariance."""
    if not isfinite(reading) or not isfinite(noise_variance) or noise_variance < 0.0:
        raise ValueError("need a finite reading and finite nonnegative noise variance")
    innovation = reading - 20.0
    s = 5.0 + noise_variance
    return 20.0 + 4.0 * innovation / s, innovation / s, -4.0 / s


def offset_noise(elapsed: float, decay: float, intensity: float = 0.04) -> float:
    """Accumulated variance for dx = -decay*x dt + sqrt(intensity) dW."""
    if any(not isfinite(value) or value < 0 for value in (elapsed, decay, intensity)):
        raise ValueError("need finite nonnegative time, decay, and intensity")
    if decay == 0.0:
        return intensity * elapsed
    # expm1 avoids subtracting two almost equal floating-point numbers.
    return intensity * (-expm1(-2.0 * decay * elapsed)) / (2.0 * decay)


def posterior_particles(likelihoods: Sequence[float]) -> tuple[float, ...]:
    """Equal-prior particles with finite nonnegative observation likelihoods."""
    if not likelihoods or any(not isfinite(x) or x < 0.0 for x in likelihoods):
        raise ValueError("need finite nonnegative likelihoods")
    scale = max(likelihoods)
    if scale == 0:
        raise ValueError("observation has zero evidence under all particles")
    scaled = [value / scale for value in likelihoods]
    total = fsum(scaled)
    return tuple(value / total for value in scaled)


def gain_variance(half_spacing: float) -> float:
    """Slope variance for unit-noise readings taken at +/-half_spacing."""
    if not isfinite(half_spacing) or half_spacing <= 0.0:
        raise ValueError(
            "zero spacing leaves gain unidentifiable; use positive spacing"
        )
    return 0.5 / (half_spacing * half_spacing)


def gaussian_density(x: float, mean: float, variance: float) -> float:
    """Density of a one-dimensional Gaussian."""
    return exp(-((x - mean) ** 2) / (2 * variance)) / sqrt(2 * pi * variance)


@dataclass(frozen=True)
class Curve:
    label: str
    color: str
    xs: tuple[float, ...]
    ys: tuple[float, ...]
    dash: str = ""
    markers_only: bool = False


def draw_svg(
    path: Path,
    title: str,
    subtitle: str,
    xlabel: str,
    ylabel: str,
    curves: Sequence[Curve],
) -> None:
    """Make a standalone, browser-readable SVG from finite monotonically ordered data."""
    xmin, xmax = min(min(c.xs) for c in curves), max(max(c.xs) for c in curves)
    ymin = min(0.0, min(min(c.ys) for c in curves))
    ymax = max(0.0, max(max(c.ys) for c in curves)) * 1.08
    if ymin == ymax:
        ymax = ymin + 1.0
    left, top, width, height = 102, 92, 556, 224

    def sx(x: float) -> float:
        return left + width * (x - xmin) / (xmax - xmin)

    def sy(y: float) -> float:
        return top + height * (ymax - y) / (ymax - ymin)

    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 940 415" role="img">',
        f"<title>{escape(title)}</title><desc>{escape(subtitle)}</desc>",
        '<rect width="940" height="415" rx="12" fill="#fff"/>',
        '<g font-family="system-ui,sans-serif" fill="#172033" font-size="14">',
        f'<text x="34" y="39" font-size="25" font-weight="700">{escape(title)}</text>',
        f'<text x="34" y="65">{escape(subtitle)}</text>',
    ]
    for i in range(5):
        xval = xmin + (xmax - xmin) * i / 4
        yval = ymin + (ymax - ymin) * i / 4
        x, y = sx(xval), sy(yval)
        svg.extend(
            (
                f'<path d="M{left} {y:.2f}h{width}" stroke="#d7deeb"/>',
                f'<text x="{left - 12}" y="{y + 5:.2f}" text-anchor="end">{yval:.3g}</text>',
                f'<text x="{x:.2f}" y="{top + height + 24}" text-anchor="middle">{xval:.3g}</text>',
            )
        )
    svg.extend(
        (
            f'<path d="M{left} {top}v{height}h{width}" fill="none" stroke="#556179"/>',
            f'<text x="{left + width / 2}" y="380" text-anchor="middle">{escape(xlabel)}</text>',
            f'<text transform="translate(34 204) rotate(-90)" text-anchor="middle">{escape(ylabel)}</text>',
        )
    )
    for i, curve in enumerate(curves):
        points = " ".join(
            f"{sx(x):.2f},{sy(y):.2f}" for x, y in zip(curve.xs, curve.ys, strict=True)
        )
        dash = f' stroke-dasharray="{curve.dash}"' if curve.dash else ""
        ly = 119 + i * 34
        if curve.markers_only:
            svg.extend(
                f'<circle cx="{sx(x):.2f}" cy="{sy(y):.2f}" r="2.2" fill="{curve.color}" fill-opacity=".75"/>'
                for x, y in zip(curve.xs, curve.ys, strict=True)
            )
        else:
            svg.append(
                f'<polyline points="{points}" fill="none" stroke="{curve.color}" stroke-width="3"{dash}/>'
            )
        svg.extend(
            (
                f'<path d="M690 {ly}h27" stroke="{curve.color}" stroke-width="3"{dash}/>',
                f'<text x="728" y="{ly + 5}">{escape(curve.label)}</text>',
            )
        )
    svg.append("</g></svg>\n")
    path.write_text("\n".join(svg), encoding="utf-8")


def render_all(destination: Path, noise_variance: float) -> None:
    """Render the five experiment figures into an existing or new directory."""
    destination.mkdir(parents=True, exist_ok=True)
    colors = ("#163d8f", "#bd4b0a", "#008566", "#7745a8", "#10182a")
    betas = tuple(i / 20 for i in range(61))
    results = [variance_comparison(beta, noise_variance) for beta in betas]
    draw_svg(
        destination / "conditional-cubature.svg",
        "What the approximation misses",
        f"Synthetic calibration; additive noise variance = {noise_variance:g}.",
        "Interaction coefficient beta",
        "Innovation variance",
        [
            Curve(name, color, betas, tuple(r[name] for r in results), dash)
            for name, color, dash in zip(
                results[0], colors, ("", "5 3", "", "", "2 5"), strict=True
            )
        ],
    )
    rs = tuple(i / 20 for i in range(121))
    updates = [bias_update(23.0, r) for r in rs]
    draw_svg(
        destination / "kalman-coupling.svg",
        "One reading couples temperature and bias",
        "Reading 23; independent prior before the update.",
        "Probe noise variance",
        "Posterior cross-covariance",
        [Curve("Temperature vs. bias", colors[0], rs, tuple(x[2] for x in updates))],
    )
    times = tuple(i / 20 for i in range(121))
    draw_svg(
        destination / "interval-noise.svg",
        "Time between readings matters",
        "Same noise intensity. Mean reversion limits long-gap uncertainty.",
        "Elapsed time (s)",
        "Added variance",
        [
            Curve(label, color, times, tuple(offset_noise(t, rate) for t in times))
            for label, color, rate in zip(
                ("Random walk", "Mean reverting"), colors[:2], (0.0, 0.6), strict=True
            )
        ],
    )
    xs = tuple(i / 20 for i in range(-120, 121))
    draw_svg(
        destination / "two-modes.svg",
        "Two explanations vs. one Gaussian",
        "The density curves share a mean and variance, but differ in shape.",
        "Calibration offset",
        "Probability density",
        [
            Curve(
                "Two modes",
                colors[0],
                xs,
                tuple(
                    (gaussian_density(x, -2, 1) + gaussian_density(x, 2, 1)) * 0.5
                    for x in xs
                ),
            ),
            Curve(
                "Matched Gaussian",
                colors[1],
                xs,
                tuple(gaussian_density(x, 0, 5) for x in xs),
            ),
        ],
    )
    gaps = tuple(0.25 + i / 40 for i in range(81))
    draw_svg(
        destination / "calibration-spacing.svg",
        "Near-identical inputs cannot pin down gain",
        "Two synthetic readings with independent unit-variance noise.",
        "Half-spacing of calibration inputs",
        "Gain variance",
        [
            Curve(
                "Variance of fitted gain",
                colors[0],
                gaps,
                tuple(gain_variance(d) for d in gaps),
            )
        ],
    )


def main() -> None:
    """Print key numbers and write the SVG figures."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument(
        "--beta", type=float, default=1.0, help="coefficient for the printed example"
    )
    parser.add_argument(
        "--noise-variance",
        type=float,
        default=0.5,
        help="variance for the conditional chart",
    )
    args = parser.parse_args()
    try:
        variances = variance_comparison(args.beta, args.noise_variance)
    except ValueError as exc:
        parser.error(str(exc))
    render_all(args.out, args.noise_variance)
    for label, value in variances.items():
        print(f"{label}: {value:.6g}")
    print("Temperature/bias update:", bias_update(23, 1))
    print("Particle weights:", posterior_particles((0.2, 0.8)))


if __name__ == "__main__":
    main()
