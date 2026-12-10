"""Compare acceleration noise with coefficient noise on a synthetic linear bench."""

from __future__ import annotations

import argparse
import csv
from collections.abc import Sequence
from pathlib import Path

from estimation_lab import Curve, draw_svg


def position_variance(duration: float, intensity: float, gain: float = 1.0) -> float:
    """Process-only position variance for a random-walk driving state."""
    return intensity * gain**2 * duration**5 / 20.0


def run(output: Path) -> None:
    """Export the calculation used in the chapter, not estimated or measured data."""
    output.mkdir(parents=True, exist_ok=True)
    gains = tuple(index / 20 for index in range(41))
    acceleration = tuple(position_variance(1.0, 1.0) for _ in gains)
    coefficient = tuple(position_variance(1.0, 1.0, gain) for gain in gains)
    with (output / "same-state-different-noise.csv").open(
        "w", encoding="utf-8", newline=""
    ) as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("gain_m_s2", "acceleration_var_m2", "coefficient_var_m2"))
        writer.writerows(
            tuple(f"{value:.8g}" for value in row)
            for row in zip(gains, acceleration, coefficient, strict=True)
        )
    draw_svg(
        output / "same-state-different-noise.svg",
        "Same state size, different uncertainty",
        "One-second interval. Intensities match at gain 1 m/s².",
        "Bench gain (m/s² per unit coefficient)",
        "Added position variance (m²)",
        (
            Curve("Acceleration noise", "#8d4a14", gains, acceleration, "7 5"),
            Curve("Coefficient noise", "#2458a6", gains, coefficient),
        ),
    )


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    run(parser.parse_args(argv).out)


if __name__ == "__main__":
    main()
