"""Draw winner slices and purchase-date contours for the July example."""

from argparse import ArgumentParser
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Final

from notes.personal_finance.cashback_float import BANK_APY, DEBIT_REWARD, mean_float_return

FIRST_FLOAT: Final = 61
LAST_FLOAT: Final = 31
APY_LIMIT: Final = 0.10
DEBIT_FRONT: Final = 0.03
DEBIT_BACK: Final = 0.01
DEBIT_FILL: Final = "#dceafa"
CREDIT_FILL: Final = "#d8eee4"
TIMING_FILL: Final = "#ffe394"


@dataclass(frozen=True)
class Axes:
    """Coordinate transform for one chart panel."""

    top: int
    height: int
    minimum: float
    maximum: float
    width: int = 490
    left: int = 76

    def x(self, apy: float) -> float:
        return self.left + (apy / APY_LIMIT) * self.width

    def y(self, value: float) -> float:
        return self.top + self.height * (self.maximum - value) / (self.maximum - self.minimum)


def _svg(height: int, label: str) -> list[str]:
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 660 {height}" class="cashback-region" role="img" aria-label="{label}">',
        f'<rect width="660" height="{height}" rx="9" fill="#f8fafc"/>',
        '<style>.cashback-region text{font:15px system-ui,sans-serif;fill:#172c3c}.cashback-region .title{font-weight:700}'
        '.cashback-region .fine{font-size:13px}.cashback-region .grid{stroke:#647785;stroke-opacity:.30}</style>',
    ]


def _label(x: float, y: float, value: str, *, anchor: str = "start", style: str = "") -> str:
    return f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" class="{style}">{value}</text>'


def _points(axes: Axes, get_y: Callable[[float], float], *, reverse: bool = False) -> list[str]:
    indices = range(100, -1, -1) if reverse else range(101)
    return [
        f"{axes.x(apy):.2f},{axes.y(get_y(apy)):.2f}"
        for index in indices
        for apy in (APY_LIMIT * index / 100,)
    ]


def _band(
    axes: Axes,
    high: Callable[[float], float],
    low: Callable[[float], float],
    fill: str,
) -> str:
    points = " ".join(_points(axes, high) + _points(axes, low, reverse=True))
    return f'<polygon points="{points}" fill="{fill}"/>'


def _grid(axes: Axes, y_ticks: Iterable[float], *, suffix: str = "%") -> list[str]:
    right = axes.left + axes.width
    bottom = axes.top + axes.height
    result = []
    for y_tick in y_ticks:
        y = axes.y(y_tick)
        result.extend([
            f'<path class="grid" d="M{axes.left} {y:.1f}H{right}"/>',
            _label(axes.left - 9, y + 4, f"{100 * y_tick:g}{suffix}", anchor="end", style="fine"),
        ])
    for rate in range(0, 11, 2):
        x = axes.x(rate / 100)
        result.extend([
            f'<path class="grid" d="M{x:.1f} {axes.top}V{bottom}"/>',
            _label(x, bottom + 17, f"{rate}%", anchor="middle", style="fine"),
        ])
    return result


def winner_slices() -> str:
    svg = _svg(676, "Three winner slices for 1, 2, and 3 percent debit cash back")
    for x, fill, name in (
        (75, DEBIT_FILL, "Debit all month"),
        (254, TIMING_FILL, "Date decides"),
        (422, CREDIT_FILL, "Credit all month"),
    ):
        svg.extend([
            f'<rect x="{x}" y="20" width="20" height="15" fill="{fill}" stroke="#607080"/>',
            _label(x + 26, 33, name),
        ])
    for index, debit in enumerate((0.01, 0.02, 0.03)):
        axes = Axes(top=79 + index * 190, height=139, minimum=0, maximum=0.04)
        svg.append(_label(axes.left, axes.top - 12, f"Debit cash back: {debit:.0%}", style="title"))

        def edge(apy: float, days: int) -> float:
            return max(axes.minimum, debit - mean_float_return((days,), apy))

        def upper(apy: float) -> float:
            return edge(apy, LAST_FLOAT)

        def lower(apy: float) -> float:
            return edge(apy, FIRST_FLOAT)

        svg.extend([
            _band(axes, lambda _: axes.maximum, upper, CREDIT_FILL),
            _band(axes, upper, lower, TIMING_FILL),
            _band(axes, lower, lambda _: axes.minimum, DEBIT_FILL),
        ])
        svg.extend(_grid(axes, (0, 0.01, 0.02, 0.03, 0.04)))
    svg.extend([
        '<text x="19" y="336" transform="rotate(-90 19 336)" text-anchor="middle">Credit cash back</text>',
        _label(320, 656, "Bank APY", anchor="middle"),
        "</svg>",
    ])
    return "\n".join(svg) + "\n"


def cutoff_contours() -> str:
    svg = _svg(435, "July cutoff dates as a function of bank APY and the debit minus credit reward gap")
    axes = Axes(top=55, height=310, minimum=0, maximum=0.017, width=480)
    svg.extend([
        _label(axes.left, 27, "Latest July date when credit matches or beats debit", style="title"),
        _band(axes, lambda _: axes.maximum, lambda apy: mean_float_return((FIRST_FLOAT,), apy), DEBIT_FILL),
        _band(axes, lambda apy: mean_float_return((FIRST_FLOAT,), apy),
              lambda apy: mean_float_return((LAST_FLOAT,), apy), TIMING_FILL),
        _band(axes, lambda apy: mean_float_return((LAST_FLOAT,), apy), lambda _: 0.0, CREDIT_FILL),
    ])
    svg.extend(_grid(axes, (0, 0.004, 0.008, 0.012, 0.016), suffix=""))
    for day in (1, 8, 15, 22, 31):
        float_days = FIRST_FLOAT - day + 1

        def contour(apy: float) -> float:
            return mean_float_return((float_days,), apy)

        points = " ".join(_points(axes, contour))
        share = day / (FIRST_FLOAT - LAST_FLOAT + 1)
        svg.extend([
            f'<polyline points="{points}" fill="none" stroke="#675322" stroke-width="1.2"/>',
            _label(axes.x(APY_LIMIT) + 9, axes.y(contour(APY_LIMIT)) + 4,
                   f"Jul {day} · {share:.0%}", style="fine"),
        ])
    example_x = axes.x(BANK_APY)
    example_y = axes.y(DEBIT_REWARD - 0.025)
    svg.extend([
        f'<circle cx="{example_x:.1f}" cy="{example_y:.1f}" r="5" fill="#172c3c" stroke="#fff" stroke-width="2"/>',
        _label(139, 86, "Debit all month"),
        _label(378, 348, "Credit all month"),
        '<text x="19" y="212" transform="rotate(-90 19 212)" text-anchor="middle">Debit minus credit (percentage points)</text>',
        _label(317, 412, "Bank APY", anchor="middle"),
        "</svg>",
    ])
    return "\n".join(svg) + "\n"


def side_debit_edges(apy: float) -> tuple[float, ...]:
    """Split the side face wherever a binding surface meets zero credit cash back."""
    crossings = (mean_float_return((days,), apy) for days in (FIRST_FLOAT, LAST_FLOAT))
    return (DEBIT_BACK, *sorted(d for d in crossings if DEBIT_BACK < d < DEBIT_FRONT), DEBIT_FRONT)


def winner_volume() -> str:
    """Project the two binding surfaces and the three volumes into an SVG."""
    front, back = DEBIT_FRONT, DEBIT_BACK
    height = 0.04
    svg = _svg(462, "Three-dimensional reward space: debit, timing-dependent, and credit regions")

    def point(apy: float, credit: float, debit: float) -> str:
        width = apy / APY_LIMIT
        depth = (front - debit) / (front - back)
        x = 83 + 370 * width + 137 * depth
        y = 312 + 48 * width - 90 * depth - 174 * credit / height
        return f"{x:.2f},{y:.2f}"

    def edge(apy: float, debit: float, days: int) -> float:
        return max(0.0, debit - mean_float_return((days,), apy))

    rates = [APY_LIMIT * index / 100 for index in range(101)]

    def polygon(points: Iterable[str], fill: str, opacity: float = 1.0) -> str:
        joined = " ".join(points)
        return (f'<polygon points="{joined}" fill="{fill}" fill-opacity="{opacity}" '
                'stroke="#4d6670" stroke-opacity=".57" stroke-width=".9"/>')

    def face(debit: float, opacity: float) -> list[str]:
        rings = [
            [point(a, 0.0, debit) for a in rates],
            [point(a, edge(a, debit, FIRST_FLOAT), debit) for a in rates],
            [point(a, edge(a, debit, LAST_FLOAT), debit) for a in rates],
            [point(a, height, debit) for a in rates],
        ]
        return [
            polygon(rings[i] + rings[i + 1][::-1], color, opacity)
            for i, color in enumerate((DEBIT_FILL, TIMING_FILL, CREDIT_FILL))
        ]

    for x, fill, name in (
        (83, DEBIT_FILL, "Debit all month"),
        (264, TIMING_FILL, "Date decides"),
        (433, CREDIT_FILL, "Credit all month"),
    ):
        svg.extend([
            f'<rect x="{x}" y="17" width="20" height="15" fill="{fill}" stroke="#607080"/>',
            _label(x + 26, 30, name),
        ])

    svg.extend(face(back, 0.68))
    for days, color in ((FIRST_FLOAT, "#eed077"), (LAST_FLOAT, "#fff2bb")):
        near = [point(a, edge(a, front, days), front) for a in rates]
        # A surface ends where credit cash back reaches zero. Its far edge
        # follows that intersection rather than stretching across the floor.
        far = []
        for a in reversed(rates):
            debit = max(back, mean_float_return((days,), a))
            far.append(point(a, edge(a, debit, days), debit))
        svg.append(polygon(near + far, color, 0.63))

    # At maximum APY, split the face at each zero-credit crossing so that
    # interpolation inside each strip stays on one linear piece.
    apy = APY_LIMIT
    edges = side_debit_edges(apy)
    for near_debit, far_debit in zip(edges[1:], edges):
        near_bounds = [0.0, edge(apy, near_debit, FIRST_FLOAT), edge(apy, near_debit, LAST_FLOAT), height]
        far_bounds = [0.0, edge(apy, far_debit, FIRST_FLOAT), edge(apy, far_debit, LAST_FLOAT), height]
        for i, color in enumerate((DEBIT_FILL, TIMING_FILL, CREDIT_FILL)):
            svg.append(polygon([
                point(apy, near_bounds[i], near_debit), point(apy, far_bounds[i], far_debit),
                point(apy, far_bounds[i + 1], far_debit), point(apy, near_bounds[i + 1], near_debit),
            ], color, 0.86))
    svg.extend(face(front, 0.88))
    svg.append(polygon([point(a, height, d) for a, d in
                        ((0.0, front), (APY_LIMIT, front), (APY_LIMIT, back), (0.0, back))],
                       "none"))
    for tick in range(5):
        svg.append(_label(75, 317 - 43.5 * tick, f"{tick}%", anchor="end", style="fine"))
    for tick in range(0, 11, 2):
        svg.append(_label(83 + 37 * tick, 332 + 4.8 * tick, f"{tick}%", anchor="middle", style="fine"))
    for tick in range(1, 4):
        depth = (3 - tick) / 2
        svg.append(_label(479 + 137 * depth, 380 - 90 * depth, f"{tick}%", style="fine"))
    svg.extend([
        '<text x="24" y="227" transform="rotate(-90 24 227)" text-anchor="middle">Credit cash back</text>',
        _label(264, 399, "Bank APY", anchor="middle"),
        '<text x="550" y="379" transform="rotate(-33 550 379)" text-anchor="middle">Debit cash back</text>',
        _label(83, 440, "July purchases · payment on August 31", style="fine"),
        "</svg>",
    ])
    return "\n".join(svg) + "\n"


def main() -> None:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="existing output directory")
    args = parser.parse_args()
    (args.output / "cashback-winner-volume.svg").write_text(winner_volume(), encoding="utf-8")
    (args.output / "cashback-winner-slices.svg").write_text(winner_slices(), encoding="utf-8")
    (args.output / "cashback-cutoff-contours.svg").write_text(cutoff_contours(), encoding="utf-8")


if __name__ == "__main__":
    main()
