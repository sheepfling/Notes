"""Check that each allowed yes/no pattern has an explicit finite witness."""
from itertools import product
from typing import Sequence

import pytest

TABLES: dict[str, list[list[int]]] = {
    "0000": [[0, 1], [0, 0]],
    "0001": [[1, 0], [0, 0]],
    "0010": [[0, 2, 1], [1, 0, 2], [2, 1, 0]],
    "0011": [[1, 0, 2], [0, 2, 1], [2, 1, 0]],
    "0100": [[0, 1, 2], [1, 0, 1], [2, 0, 0]],
    "0101": [[0, 1, 2], [1, 0, 0], [2, 0, 0]],
    "0110": [[0, 1, 2, 3, 4], [1, 0, 3, 4, 2], [2, 3, 4, 0, 1], [3, 4, 1, 2, 0], [4, 2, 0, 1, 3]],
    "0111": [[0, 1, 2, 3, 4, 5], [1, 0, 3, 2, 5, 4], [2, 3, 4, 5, 0, 1], [3, 2, 5, 4, 1, 0], [4, 5, 0, 1, 3, 2], [5, 4, 1, 0, 2, 3]],
    "1000": [[0, 1], [0, 1]],
    "1001": [[0, 0], [0, 0]],
    "1100": [[0, 1, 0], [0, 1, 1], [0, 1, 2]],
    "1101": [[0, 0], [0, 1]],
    "1110": [[0, 1, 2, 3, 4, 5], [1, 0, 3, 2, 5, 4], [2, 4, 0, 5, 1, 3], [3, 5, 1, 4, 0, 2], [4, 2, 5, 0, 3, 1], [5, 3, 4, 1, 2, 0]],
    "1111": [[0, 1], [1, 0]],
}


def flags(t: Sequence[Sequence[int]]) -> str:
    """Return exact membership bits in the order A, I, D, C."""
    values = range(len(t))
    associative = all(t[t[a][b]][c] == t[a][t[b][c]]
                      for a, b, c in product(values, repeat=3))
    identity = any(all(t[e][a] == t[a][e] == a for a in values)
                   for e in values)
    division = all(set(row) == set(values) for row in t) and all(
        {t[a][b] for a in values} == set(values) for b in values
    )
    commutative = all(t[a][b] == t[b][a] for a, b in product(values, repeat=2))
    return "".join(str(int(bit)) for bit in (associative, identity, division, commutative))


def test_witnesses_cover_exactly_the_allowed_patterns() -> None:
    expected = {
        "".join(bits) for bits in product("01", repeat=4)
        if bits[:3] != ("1", "0", "1")
    }
    assert len(TABLES) == 14 and set(TABLES) == expected


@pytest.mark.parametrize("pattern, table", TABLES.items(), ids=list(TABLES))
def test_witness_has_exact_properties(pattern: str, table: list[list[int]]) -> None:
    assert flags(table) == pattern
