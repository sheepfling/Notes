"""Regenerate the baseline cash-back figure from the modeled calendar."""

from datetime import date
from math import expm1, log1p
from typing import Final

from notes.personal_finance.cashback_float import (
    APY_DAY_BASIS,
    BANK_APY,
    CREDIT_REWARD,
    DEBIT_REWARD,
    YEAR,
    holding_periods,
)


_ENGLISH_MONTHS: Final = ("Jan", "Feb", "Mar", "Apr", "May", "Jun",
                          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def chart_svg() -> str:
    """Render the published non-leap-year example as an SVG string."""
    delays = holding_periods(YEAR)
    daily_growth = log1p(BANK_APY) / APY_DAY_BASIS

    def x(index: int) -> float:
        return 58 + 650 * index / (len(delays) - 1)

    def y(reward: float) -> float:
        return 18 + 181 * (0.032 - reward) / 0.012

    points = " ".join(
        f"{x(index):.2f},{y(CREDIT_REWARD + expm1(daily_growth * days)):.2f}"
        for index, days in enumerate(delays)
    )
    svg = ['''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 750 262" role="img" aria-labelledby="title desc">
<title id="title">Cash back plus interest by purchase date in 2027</title>
<desc id="desc">Debit stays at 3 percent. Credit traces a sawtooth as the remaining float falls through each month, ranging from 2.30 to 2.66 percent.</desc>
<style>text{font:14px system-ui,sans-serif;fill:#233344}.grid{stroke:#d2dbe5}</style>
<rect width="750" height="262" rx="8" fill="#f8fafc"/>''']
    for reward in (0.022, 0.024, 0.026, 0.028, 0.030):
        yy = y(reward)
        svg.append(f'<path class="grid" d="M58 {yy:.2f}H708"/><text x="50" y="{yy+4:.2f}" text-anchor="end">{reward:.1%}</text>')
    for month, label in enumerate(_ENGLISH_MONTHS, start=1):
        xx = x((date(YEAR, month, 15) - date(YEAR, 1, 1)).days)
        svg.append(f'<text x="{xx:.2f}" y="215" text-anchor="middle">{label}</text>')
    svg += [
        f'<path d="M58 {y(DEBIT_REWARD):.2f}H708" stroke="#0a6b57" stroke-width="2.5" stroke-dasharray="8 4"/>',
        f'<polyline points="{points}" fill="none" stroke="#265cab" stroke-width="2.4" stroke-linejoin="round"/>',
        '<path d="M175 242H208" stroke="#0a6b57" stroke-width="2.5" stroke-dasharray="8 4"/><text x="216" y="247">Debit cash back</text>',
        '<path d="M390 242H423" stroke="#265cab" stroke-width="2.4"/><text x="431" y="247">Credit cash back + bank interest</text>',
        '</svg>',
    ]
    return "\n".join(svg) + "\n"


if __name__ == "__main__":
    print(chart_svg(), end="")
