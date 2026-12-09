"""Exact moments for state-dependent diffusion and a thermometer bias floor."""

from __future__ import annotations

import argparse
from math import expm1, isfinite, sqrt
from pathlib import Path

from estimation_lab import Curve, draw_svg


def diffusion_variance(
    elapsed: float, sigma: float, initial: float = 1.0
) -> tuple[float, float]:
    """Exact Itô variance and variance with the diffusion frozen at the mean."""
    if (
        not all(isfinite(x) for x in (elapsed, sigma, initial))
        or min(elapsed, sigma) < 0
    ):
        raise ValueError("need finite inputs and nonnegative time and sigma")
    exponent = sigma * sigma * elapsed
    return initial**2 * expm1(exponent), initial**2 * exponent


def average_error_sd(
    samples: int, bias_sd: float, readout_sd: float
) -> tuple[float, float]:
    """Across-trial SD for persistent versus independently redrawn calibration error."""
    if samples < 1 or not all(isfinite(x) and x >= 0 for x in (bias_sd, readout_sd)):
        raise ValueError("need a positive sample count and finite nonnegative scales")
    return sqrt(bias_sd**2 + readout_sd**2 / samples), sqrt(
        (bias_sd**2 + readout_sd**2) / samples
    )


def render(out: Path, sigma: float) -> None:
    out.mkdir(parents=True, exist_ok=True)
    times = tuple(k / 25 for k in range(101))
    variances = tuple(diffusion_variance(t, sigma) for t in times)
    draw_svg(
        out / "state-dependent-diffusion.svg",
        "Diffusion that grows with the state",
        "The mean stays fixed; freezing the diffusion still misses variance.",
        "Time",
        "Variance",
        [
            Curve("Exact Itô moment", "#0369a1", times, tuple(x[0] for x in variances)),
            Curve(
                "Frozen at the mean",
                "#b45309",
                times,
                tuple(x[1] for x in variances),
                "5 4",
            ),
        ],
    )
    steps = tuple(float(k) for k in range(13))
    scales = tuple(average_error_sd(2 ** int(k), 0.25, 0.12) for k in steps)
    draw_svg(
        out / "calibration-floor.svg",
        "More readings cannot average away one bias",
        "Across independent trials, a fixed in-trial bias leaves an uncertainty floor.",
        "log₂(number of readings)",
        "SD of average (°C)",
        [
            Curve(
                "Offset held per trial", "#0369a1", steps, tuple(x[0] for x in scales)
            ),
            Curve(
                "Offset redrawn", "#b45309", steps, tuple(x[1] for x in scales), "5 4"
            ),
        ],
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--sigma", type=float, default=0.55)
    args = parser.parse_args()
    if not 0 <= args.sigma <= 2:
        parser.error("--sigma must be between 0 and 2")
    render(args.out, args.sigma)


if __name__ == "__main__":
    main()
