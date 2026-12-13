"""Enumerate labeled operation tables of order at most three."""
import json
from collections import Counter
from itertools import product
from pathlib import Path
from typing import Sequence

Table = list[list[int]]


def classify(t: Sequence[Sequence[int]]) -> dict[str, bool]:
    xs = range(len(t))
    pairs = list(product(xs, repeat=2))
    triples = list(product(xs, repeat=3))
    left_id = {e for e in xs if all(t[e][a] == a for a in xs)}
    right_id = {e for e in xs if all(t[a][e] == a for a in xs)}
    left_zero = {e for e in xs if all(t[e][a] == e for a in xs)}
    right_zero = {e for e in xs if all(t[a][e] == e for a in xs)}
    rows = all(len(set(row)) == len(t) for row in t)
    cols = all(len({t[a][b] for a in xs}) == len(t) for b in xs)
    def assoc(a: int, b: int, c: int) -> bool:
        return t[t[a][b]][c] == t[a][t[b][c]]
    def generated(a: int) -> set[int]:
        current = {a}
        while True:
            extended = current | {t[x][y] for x, y in product(current, repeat=2)}
            if extended == current:
                return current
            current = extended
    return {
        "associative": all(assoc(*abc) for abc in triples),
        "commutative": all(t[a][b] == t[b][a] for a, b in pairs),
        "left_identity": bool(left_id),
        "right_identity": bool(right_id),
        "identity": bool(left_id & right_id),
        "left_zero": bool(left_zero),
        "right_zero": bool(right_zero),
        "absorbing_element": bool(left_zero & right_zero),
        "left_projection": all(t[a][b] == a for a, b in pairs),
        "right_projection": all(t[a][b] == b for a, b in pairs),
        "left_cancellative": rows,
        "right_cancellative": cols,
        "quasigroup": rows and cols,
        "idempotent": all(t[a][a] == a for a in xs),
        "left_alternative": all(assoc(a, a, b) for a, b in pairs),
        "right_alternative": all(assoc(a, b, b) for a, b in pairs),
        "flexible": all(assoc(a, b, a) for a, b in pairs),
        "power_associative": all(
            all(assoc(*xyz) for xyz in product(generated(a), repeat=3)) for a in xs
        ),
        "medial": all(
            t[t[a][b]][t[c][d]] == t[t[a][c]][t[b][d]]
            for a, b, c, d in product(xs, repeat=4)
        ),
    }


def scan():
    examples: dict[tuple[str, str], Table] = {}
    counts = Counter()
    scanned = {}
    for n in (1, 2, 3):
        scanned[n] = 0
        for data in product(range(n), repeat=n*n):
            t = [list(data[i:i+n]) for i in range(0, n*n, n)]
            flags = classify(t)
            scanned[n] += 1
            for a in flags:
                if flags[a]:
                    counts[a] += 1
                    for b in flags:
                        if not flags[b]:
                            examples.setdefault((a, b), t)
    return {
        "tables_by_order": scanned,
        "property_counts": dict(sorted(counts.items())),
        "first_counterexamples": {
            f"{a} does not imply {b}": t for (a, b), t in sorted(examples.items())
        },
        "scope": "All labeled operations of orders 1–3. An absent witness proves nothing by itself.",
    }


if __name__ == "__main__":
    results = scan()
    target = Path("finite-counterexamples.json")
    target.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{sum(results['tables_by_order'].values()):,} tables; "
          f"{len(results['first_counterexamples'])} pairwise non-implications witnessed.")
