"""Check the note's finite enumeration and explicit countermodels."""
from fractions import Fraction
from itertools import product
from pathlib import Path
from runpy import run_path

import pytest

LAB = Path(__file__).resolve().parents[2] / "notes/abstract-algebra/algebra-laws"
LAB_FUNCTIONS = run_path(str(LAB / "scan_magma_laws.py"))
classify = LAB_FUNCTIONS["classify"]
scan = LAB_FUNCTIONS["scan"]


@pytest.fixture(scope="module")
def results():
    return scan()


def test_scan_counts_and_witnesses(results):
    assert results["tables_by_order"] == {1: 1, 2: 16, 3: 19683}
    assert len(results["property_counts"]) == 19
    witnesses = results["first_counterexamples"]
    assert len(witnesses) == 309
    for label, table in witnesses.items():
        a, b = label.split(" does not imply ")
        flags = classify(table)
        assert flags[a] and not flags[b], label


@pytest.mark.parametrize(
    "premise, consequence",
    [
        ("associative", "left_alternative"),
        ("associative", "right_alternative"),
        ("associative", "flexible"),
        ("associative", "power_associative"),
        ("commutative", "flexible"),
        ("idempotent", "power_associative"),
    ],
)
def test_known_implications_are_consistent_with_small_scan(results, premise, consequence):
    assert f"{premise} does not imply {consequence}" not in results["first_counterexamples"]


def test_illustrative_tables():
    left_projection = classify([[0, 0], [1, 1]])
    assert left_projection["associative"] and left_projection["medial"]
    assert left_projection["left_zero"] and left_projection["right_identity"]
    assert not left_projection["right_zero"] and not left_projection["left_identity"]
    flexible = classify([[1, 0], [0, 0]])
    assert flexible["flexible"] and not flexible["power_associative"]
    power_associative = classify([[0, 0, 0], [0, 0, 0], [0, 2, 2]])
    assert power_associative["power_associative"] and not power_associative["flexible"]


def test_average_is_medial_but_not_associative():
    def avg(a, b):
        return (a + b) / 2

    vals = [Fraction(i) for i in range(-3, 4)]
    assert all(
        avg(avg(a, b), avg(c, d)) == avg(avg(a, c), avg(b, d))
        for a, b, c, d in product(vals, repeat=4)
    )
    a, b = Fraction(0), Fraction(4)
    assert avg(avg(a, a), b) == 2 and avg(a, avg(a, b)) == 1
    assert avg(avg(b, a), a) == 1 and avg(b, avg(a, a)) == 2


def test_median_identity_on_small_chain():
    def med(a, b, c):
        return sorted((a, b, c))[1]

    assert all(
        med(a, b, med(c, d, e)) == med(med(a, b, c), med(a, b, d), e)
        for a, b, c, d, e in product(range(5), repeat=5)
    )
