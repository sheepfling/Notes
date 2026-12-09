"""Closed-form process covariances for three synthetic laboratory models."""

from __future__ import annotations

import argparse
from math import exp, expm1, factorial, fsum, isfinite, sin
from pathlib import Path

from estimation_lab import Curve, draw_svg
from wiener_lab import process_covariance

# Store the independent entries of a symmetric 2 by 2 covariance.
Covariance = tuple[float, float, float]  # pp, pv, vv


def _check(t: float, rate: float, q: float) -> None:
    if not all(isfinite(x) and x >= 0 for x in (t, rate, q)):
        raise ValueError(
            "elapsed time, rate and intensity must be finite and nonnegative"
        )


def driven(t: float, q: float) -> Covariance:
    """Commanded double integrator; the known command does not enter Q."""
    _check(t, 0, q)
    return q * t**3 / 3, q * t**2 / 2, q * t


def spring(t: float, omega: float, q: float) -> Covariance:
    """Undamped spring, with white forcing on velocity."""
    _check(t, omega, q)
    z = omega * t
    if omega == 0 or z == 0:
        return driven(t, q)
    sinc2 = sin(2 * z) / (2 * z)
    if z < 0.01:
        # Series for (1 - sinc(2z)) / (2z²), avoiding cancellation.
        pshape = 1 / 3 - z**2 / 15 + 2 * z**4 / 315 - z**6 / 2835
    else:
        pshape = (1 - sinc2) / (2 * z**2)
    return q * t**3 * pshape, q * t**2 * (sin(z) / z) ** 2 / 2, q * t * (1 + sinc2) / 2


def damper(t: float, decay: float, q: float) -> Covariance:
    """Linear velocity drag and white forcing; command on/off shares this Q."""
    _check(t, decay, q)
    z = decay * t
    if decay == 0 or z == 0:
        return driven(t, q)
    a = -expm1(-z) / z
    b = -expm1(-2 * z) / (2 * z)
    if z < 0.1:
        # Integral of (1-exp(-z*s))²/z² on 0<=s<=1.
        pshape = fsum(
            ((-2) ** n - 2 * (-1) ** n) * z ** (n - 2) / (factorial(n) * (n + 1))
            for n in range(2, 14)
        )
    else:
        pshape = (1 - 2 * a + b) / z**2
    return q * t**3 * pshape, q * t**2 * a**2 / 2, q * t * b


def damped_mean(
    t: float, decay: float, position: float, velocity: float, command: float
) -> tuple[float, float]:
    """Exact mean for a constant command and zero-mean disturbances."""
    _check(t, decay, 0)
    z = decay * t
    if z == 0:
        return position + t * velocity + 0.5 * command * t**2, velocity + t * command
    a = -expm1(-z) / z
    if z < 0.1:
        shape = fsum((-z) ** n / factorial(n + 2) for n in range(12))
    else:
        shape = (1 - a) / z
    return position + t * a * velocity + command * t**2 * shape, exp(
        -z
    ) * velocity + t * a * command


def fixed_drive_error(t: float, variance: float) -> Covariance:
    """An uncertain but constant acceleration error over the whole run."""
    _check(t, 0, variance)
    return variance * t**4 / 4, variance * t**3 / 2, variance * t**2


def render(out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    times = tuple(k / 25 for k in range(101))
    models = (
        ("CWCV / known drive", "#0369a1", [driven(t, 1) for t in times]),
        ("Spring", "#0f766e", [spring(t, 1, 1) for t in times]),
        ("Damped stage", "#b45309", [damper(t, 1, 1) for t in times]),
    )
    draw_svg(
        out / "process-model-variance.svg",
        "Same forcing, different dynamics",
        "Each model has the same white acceleration-noise intensity.",
        "Gap (s)",
        "Position variance (m²)",
        [
            Curve(name, color, times, tuple(q[0] for q in values))
            for name, color, values in models
        ],
    )
    draw_svg(
        out / "process-forcing-variance.svg",
        "Same nominal drive, different forcing",
        "Velocity variances agree at one second; the models disagree away from it.",
        "Gap (s)",
        "Velocity variance (m²/s²)",
        [
            Curve(
                "White acceleration",
                "#0369a1",
                times,
                tuple(driven(t, 1)[2] for t in times),
            ),
            Curve(
                "Fixed drive error",
                "#b45309",
                times,
                tuple(fixed_drive_error(t, 1)[2] for t in times),
            ),
            Curve(
                "Wiener acceleration",
                "#0f766e",
                times,
                tuple(process_covariance(3, t, 3, held=False)[1][1] for t in times),
            ),
        ],
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    render(parser.parse_args().out)
