"""Model selection and scored prediction times do not shift between protocols."""

import csv
import sys
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parents[2] / "examples/state-estimation")
)
from position_fix_replay import Fix, fixes, truth
from replay_protocols import compare, independent, run


def test_reset_uses_only_the_first_available_fix_of_each_window() -> None:
    stream = list(fixes(truth(), 2, gaps=False))
    for i in (25, 26):
        stream[i] = Fix(stream[i].time_s, None)
    resets = independent("Scheduled bench", tuple(stream), q=0.06)
    assert resets[0] is None
    assert resets[24] is not None
    assert resets[25:28] == (None, None, None)
    assert resets[28] is not None
    assert resets[50] is None
    assert resets[51] is not None


def test_scoring_pairs_and_synthetic_artifacts(tmp_path: Path) -> None:
    reference = truth()
    stream = fixes(reference, 2, gaps=True)
    carried, reset = compare("CWCA", stream, reference, q=0.06)
    assert len(reset) == len(carried) == 72
    assert [row.t for row in reset] == [row.t for row in carried]
    assert sum(row.innovation is not None for row in carried) == 49
    assert any(a.error != b.error for a, b in zip(carried, reset, strict=True))
    run(tmp_path, trials=2)
    with (tmp_path / "phase-protocols.csv").open() as file:
        rows = list(csv.DictReader(file))
    assert len(rows) == 36
    assert len(list(tmp_path.glob("bench-replay-protocol-*.svg"))) == 3
    assert {
        (int(row["prediction_count"]), int(row["innovation_count"]))
        for row in rows
        if row["observations"] == "gaps"
    } == {(48, 48), (48, 24), (48, 26)}
