"""Check shared observations, prediction timing, and deterministic scoring."""

from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

import pytest

sys.path.insert(
    0, str(Path(__file__).resolve().parents[2] / "examples/state-estimation")
)
from position_fix_replay import DT, MODELS, fixes, replay, scores, truth, tune


def test_one_readout_stream_with_predictable_omissions() -> None:
    regular = fixes(truth(), 731, gaps=False)
    missing = fixes(truth(), 731, gaps=True)
    assert len(regular) == len(missing) == 75
    assert sum(x.position_m is None for x in missing) == 23
    for complete, gapped in zip(regular, missing, strict=True):
        assert complete.time_s == gapped.time_s
        assert gapped.position_m is None or complete == gapped


def test_prediction_is_logged_before_using_current_fix() -> None:
    stream = fixes(truth(), 731, gaps=False)
    withheld_first = (replace(stream[0], position_m=None), *stream[1:])
    for model in MODELS:
        normal = replay(model, stream)
        withheld = replay(model, withheld_first)
        assert normal[0] == withheld[0]
        assert normal[1] != withheld[1]
        assert all(p.variance_m2 > 0 for p in normal + withheld)
    with pytest.raises(ValueError, match="uniform clock"):
        replay("CWCV", (replace(stream[0], time_s=DT + 0.1),))


def test_prior_rmse_and_coverage_reproduce() -> None:
    q = tune("Scheduled bench")
    assert q == 0.015
    nominal = scores("Scheduled bench", gaps=False, trials=32, drive_offset=0, q=q)
    assert nominal[0] == pytest.approx(0.1479, abs=5e-5)
    assert nominal[2] == 2400
    shifted = scores("Scheduled bench", gaps=True, trials=32, drive_offset=0.25, q=q)
    assert shifted[0] == pytest.approx(0.1629, abs=5e-5)
    assert shifted[2] == 736
