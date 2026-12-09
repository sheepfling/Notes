"""Three synthetic experiments that separate deterministic drift from noise."""

from __future__ import annotations

import argparse
from math import cos, hypot, sin
from pathlib import Path

from estimation_lab import Curve, draw_svg
from wiener_lab import replay


def orbit_disagreement(t: float) -> float:
    """Distance between the unit circular solution and its initial tangent."""
    return hypot(cos(t) - 1, sin(t) - t)


def diffusion_variances(t: float) -> tuple[float, float, float]:
    """Integrated variances: level as amplitude, as intensity, frozen at start."""
    # Known test signal ell(s)=1+s; integrate ell(s)^2 or ell(s) over [0,t].
    return t + t**2 + t**3 / 3, t + t**2 / 2, t


def render(out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    times = tuple(j / 10 for j in range(21))
    draw_svg(
        out / "orbit-drift.svg",
        "A tangent and an orbit part ways",
        "Unit circular orbit; no measurements and no process noise.",
        "Dimensionless time",
        "Position disagreement",
        [
            Curve(
                "Tangent error", "#0369a1", times, tuple(map(orbit_disagreement, times))
            )
        ],
    )
    draw_svg(
        out / "diffusion-scaling.svg",
        "What exactly did you scale?",
        "The same prescribed signal multiplies amplitude or intensity.",
        "Time (s)",
        "Accumulated variance",
        [
            Curve(label, color, times, tuple(diffusion_variances(t)[i] for t in times))
            for i, (label, color) in enumerate(
                (
                    ("Amplitude squared", "#0369a1"),
                    ("Intensity directly", "#b45309"),
                    ("Frozen at start", "#0f766e"),
                )
            )
        ],
    )
    # The motor starts at an observation time, so no interval straddles its switch.
    times = (0.0, 0.5, 1.0, 3.0, 3.5, 4.0)
    truth = tuple(0.5 * max(0.0, t - 1.0) ** 2 for t in times)
    readings = tuple(
        x + e for x, e in zip(truth, (0.1, -0.2, 0.1, 0.6, -0.2, 0.1), strict=True)
    )
    known, _ = replay(2, times, readings, held=False, drive=(0, 0, 0, 1, 1, 1))
    hidden, _ = replay(3, times, readings, held=False)
    draw_svg(
        out / "known-input.svg",
        "The motor started before a measurement gap",
        "Same encoder readings; only one filter receives the motor command.",
        "Time (s)",
        "Position (m)",
        [
            Curve("Truth", "#334155", times, truth),
            Curve("CV + command", "#0369a1", times, known),
            Curve("CA, no command", "#b45309", times, hidden, "5 4"),
        ],
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    render(parser.parse_args().out)
