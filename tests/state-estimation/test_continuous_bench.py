"""Check phase joins, fair inputs, missing fixes and reproducible evidence."""

from __future__ import annotations

import csv
import sys
from dataclasses import replace
from pathlib import Path
from xml.etree import ElementTree

import pytest

sys.path.insert(
    0, str(Path(__file__).resolve().parents[2] / "examples/state-estimation")
)

from continuous_bench import (
    END_STEPS,
    GAPS,
    bench_step,
    diagnostics,
    observations,
    phase,
    predictions,
    reference,
    run,
)
from position_fix_replay import DRIVE, DT, MODELS, replay


def test_phase_bounds_and_shared_inputs() -> None:
    assert tuple(phase(k) for k in (1, 40, 41, 120, 121, 180)) == (0, 0, 1, 1, 2, 2)
    for k in (0, 181):
        with pytest.raises(ValueError, match="outside"):
            phase(k)
    for k in (40, 41, 120, 121):
        for model in MODELS:
            command = bench_step(model, k, 0.06)[2]
            expected = [DRIVE * DT**2 / 2, DRIVE * DT] if k == 40 else [0.0, 0.0]
            assert command[:2] == expected
            assert not any(command[2:])


def test_both_protocols_are_causal_and_missing_rows_are_not_updates() -> None:
    positions = reference()
    stream = observations(positions, 731, gaps=True)
    complete = observations(positions, 731, gaps=False)
    assert len(stream) == 180
    assert sum(row.position_m is None for row in stream) == sum(
        b - a + 1 for a, b in GAPS
    )
    assert all(
        a == b or a.position_m is None for a, b in zip(stream, complete, strict=True)
    )
    for model in MODELS:
        carried = predictions(model, stream, 0.06, "carried")
        windows = predictions(model, stream, 0.06, "windows")
        assert carried == replay(model, stream, q=0.06, step_model=bench_step)
        first, second, _ = END_STEPS
        assert carried[:first] == windows[:first]
        assert carried[first] != windows[first]
        assert carried[second] != windows[second]
        changed = (
            *stream[:second],
            replace(stream[second], position_m=999.0),
            *stream[second + 1 :],
        )
        for protocol, original in (("carried", carried), ("windows", windows)):
            assert (
                predictions(model, changed, 0.06, protocol)[: second + 1]
                == original[: second + 1]
            )
        rows = diagnostics(stream, carried, positions)
        assert all(row.prior_sd > 0 for row in rows)
        assert all(
            row.innovation is row.standardized is None
            for fix, row in zip(stream, rows, strict=True)
            if fix.position_m is None
        )


def test_exports(tmp_path: Path) -> None:
    run(tmp_path, trials=2, seed=731)
    with (tmp_path / "continuous-bench-summary.csv").open(newline="") as fp:
        rows = list(csv.DictReader(fp))
    assert len(rows) == 36
    assert {c["seconds"] for c in rows} == {"8.0", "16.0", "12.0"}
    assert all((c["gap_prior_rmse_m"] == "") == (c["case"] == "regular") for c in rows)
    with (tmp_path / "continuous-bench-trace.csv").open(newline="") as fp:
        trace = list(csv.DictReader(fp))
    assert len(trace) == 1080
    assert all((c["innovation_m"] == "") == (c["fix_m"] == "") for c in trace)
    plots = list(tmp_path.glob("*.svg"))
    assert len(plots) == 3
    for plot in plots:
        assert ElementTree.parse(plot).getroot().tag.endswith("}svg")
