"""Regression checks for the Recamán sequence figures."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import pytest

pytest.importorskip("matplotlib")

SOURCE = Path(__file__).resolve().parents[2] / "notes" / "math" / "recaman"


def load(name: str):
    spec = spec_from_file_location(name, SOURCE / f"{name}.py")
    assert spec is not None and spec.loader is not None
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_first_repeat_and_jump_lengths():
    a = load("plot_arcs").terms(24)
    assert a[:12] == [0, 1, 3, 6, 2, 7, 13, 20, 12, 21, 11, 22]
    assert len(set(a[:24])) == 24
    assert (a[19], a[20], a[23], a[24]) == (62, 42, 18, 42)
    assert [abs(v - u) for u, v in zip(a, a[1:])] == list(range(1, 25))


def test_staircase_matches_direct_mex_for_small_prefixes():
    scan = load("plot_recaman").scan
    values = load("plot_arcs").terms(512)
    for n in range(len(values)):
        visited = set(values[: n + 1])
        expected = next(k for k in range(n + 2) if k not in visited)
        changes, distinct = scan(n)
        assert changes[-1][1] == expected
        assert distinct == len(visited)


def test_million_step_staircase():
    assert load("plot_recaman").scan(1_000_000) == (
        [(0, 1), (1, 2), (4, 4), (131, 19), (99_734, 61), (181_653, 879), (328_002, 1355)],
        736_749,
    )
