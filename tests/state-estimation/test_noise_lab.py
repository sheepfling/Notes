"""Independent numeric checks for diffusion and repeated-readout examples."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

EXAMPLE = Path(__file__).resolve().parents[2] / "examples/state-estimation"
sys.path.insert(0, str(EXAMPLE))
from noise_lab import average_error_sd, diffusion_variance


def test_exact_diffusion() -> None:
    assert diffusion_variance(4, 0.5, 3) == pytest.approx((15.464536456131406, 9))
    assert diffusion_variance(0, 0.5) == (0, 0)
    exact, frozen = diffusion_variance(1e-10, 0.5)
    assert exact / frozen == pytest.approx(1.0, rel=1e-9)


def test_calibration_floor() -> None:
    held, redrawn = average_error_sd(2000, 0.25, 0.12)
    assert held == pytest.approx(0.25001439958530386)
    assert redrawn == pytest.approx(0.006200806399170997)
    assert average_error_sd(1, 0.25, 0.12) == (0.27730849247724093,) * 2


def test_cli_can_render_zero_diffusion(tmp_path: Path) -> None:
    subprocess.run(
        [
            sys.executable,
            str(EXAMPLE / "noise_lab.py"),
            "--out",
            str(tmp_path),
            "--sigma",
            "0",
        ],
        check=True,
    )
    svg = (tmp_path / "state-dependent-diffusion.svg").read_text(encoding="utf-8")
    assert "Exact Itô moment" in svg
    assert (tmp_path / "calibration-floor.svg").exists()
