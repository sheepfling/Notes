"""Compare cash back with the interest earned before a credit bill is paid."""

from argparse import ArgumentParser
from calendar import monthrange
from collections.abc import Sequence
from datetime import date
from math import expm1, log1p
from statistics import mean
from typing import Final

YEAR: Final = 2027
BANK_APY: Final = 0.04
DEBIT_REWARD: Final = 0.03
CREDIT_REWARD: Final = 0.02
APY_DAY_BASIS: Final = 365
GRID_APYS: Final = (0.005, 0.01, 0.02, 0.03, 0.04, 0.05, 0.06, 0.08)
GRID_REWARDS: Final = (0.01, 0.02, 0.025, 0.0275, 0.03)


def holding_periods(year: int, *, repayment_day: int | None = None) -> tuple[int, ...]:
    """Return one float in days per purchase date, in calendar order.

    None uses the following month-end. A fixed day must exist in every month.
    """
    if repayment_day is not None and not 1 <= repayment_day <= 28:
        raise ValueError("A fixed repayment day must be between 1 and 28.")
    delays: list[int] = []
    for month in range(1, 13):
        days = monthrange(year, month)[1]
        next_year = year + int(month == 12)
        next_month = month % 12 + 1
        pay_day = (
            monthrange(next_year, next_month)[1]
            if repayment_day is None
            else repayment_day
        )
        paid = date(next_year, next_month, pay_day)
        delays.extend((paid - date(year, month, day)).days for day in range(1, days + 1))
    return tuple(delays)


def mean_float_return(delays: Sequence[int], apy: float) -> float:
    """Return the mean pre-tax interest per dollar retained."""
    log_daily_growth = log1p(apy) / APY_DAY_BASIS
    return mean(expm1(log_daily_growth * days) for days in delays)


def break_even_apy(delays: Sequence[int], reward_gap: float) -> float:
    """Find the bank APY that offsets a positive reward gap."""
    if reward_gap <= 0 or not delays or min(delays) <= 0:
        raise ValueError("Expected a positive reward gap and positive delays.")
    low = 0.0
    # Search on log daily growth to avoid a needlessly wide APY bracket.
    # The longest purchase alone covers the aggregate gap at the upper bound.
    high = log1p(len(delays) * reward_gap) / max(delays)
    for _ in range(60):
        mid = (low + high) / 2
        if mean(expm1(mid * days) for days in delays) < reward_gap:
            low = mid
        else:
            high = mid
    return expm1(APY_DAY_BASIS * (low + high) / 2)


def july_comparison_tables() -> tuple[str, str]:
    """Render the purchase-date grid and dollar examples for the article."""
    first_day = (date(YEAR, 7, 1) - date(YEAR, 1, 1)).days
    july = holding_periods(YEAR)[first_day:first_day + monthrange(YEAR, 7)[1]]
    grid = [
        "| Bank APY | " + " | ".join(f"{100 * reward:g}%" for reward in GRID_REWARDS) + " |",
        "|--:|" + "--:|" * len(GRID_REWARDS),
    ]
    for apy in GRID_APYS:
        interest = tuple(mean_float_return((days,), apy) for days in july)
        cells = []
        for reward in GRID_REWARDS:
            latest = max(
                (day for day, value in enumerate(interest, start=1)
                 if reward + value >= DEBIT_REWARD),
                default=0,
            )
            cells.append(
                "None" if latest == 0 else "All dates" if latest == len(july) else f"July {latest}"
            )
        grid.append(f"| {apy:.2%} | " + " | ".join(cells) + " |")
    days = (1, 16, 31)
    examples = [
        "| Bank APY | Credit cash back | "
        + " | ".join(f"July {day} · {july[day - 1]} days" for day in days) + " |",
        "|--:|--:|--:|--:|--:|",
    ]
    for apy in (GRID_APYS[0], BANK_APY):
        for reward in (CREDIT_REWARD, GRID_REWARDS[2]):
            amounts = [
                f"${100 * (reward + mean_float_return((july[day - 1],), apy)):.3f}"
                for day in days
            ]
            examples.append(f"| {apy:.2%} | {reward:.2%} | " + " | ".join(amounts) + " |")
    return "\n".join(grid), "\n".join(examples)


def print_tables(delays: Sequence[int]) -> None:
    """Print Markdown rows for the modeled holding period and sensitivity tables."""
    interest = mean_float_return(delays, BANK_APY)
    print("| Days | Interest per $100 | Credit per $100 | Debit per $100 |")
    print("|--:|--:|--:|--:|")
    for day in (28, 30, 40, 45, 50, 60, 61):
        daily = mean_float_return((day,), BANK_APY)
        print(f"| {day} | ${daily * 100:.2f} | ${(CREDIT_REWARD + daily) * 100:.2f} | ${DEBIT_REWARD * 100:.2f} |")

    print("\n| Purchase month | Repayment month | Mean delay | Mean credit benefit |")
    print("|--:|--:|--:|--:|")
    for purchase, repayment in ((28, 31), (29, 31), (30, 31), (31, 28), (31, 29), (31, 30), (31, 31)):
        sample = range(repayment, repayment + purchase)
        credit = CREDIT_REWARD + mean_float_return(sample, BANK_APY)
        print(f"| {purchase} | {repayment} | {mean(sample):.1f} days | {credit:.4%} |")

    print("\n| Annual spending | Debit benefit | Credit + interest | Debit advantage |")
    print("|--:|--:|--:|--:|")
    for spend in (10_000, 20_000, 30_000, 36_500, 50_000, 100_000):
        debit = spend * DEBIT_REWARD
        credit = spend * (CREDIT_REWARD + interest)
        print(f"| ${spend:,} | ${debit:,.2f} | ${credit:,.2f} | ${debit - credit:,.2f} |")

    print("\n| Bank APY | Average effective credit benefit |")
    print("|--:|--:|")
    root = break_even_apy(delays, DEBIT_REWARD - CREDIT_REWARD)
    for apy in (0.0, 0.02, 0.035, BANK_APY, 0.06, 0.08, root, 0.10, 0.12):
        print(f"| {apy:.4%} | {CREDIT_REWARD + mean_float_return(delays, apy):.4%} |")

    for table in july_comparison_tables():
        print()
        print(table)


def main() -> None:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--tables", action="store_true", help="print the article's data tables")
    args = parser.parse_args()
    delays = holding_periods(YEAR)
    if args.tables:
        print_tables(delays)
        return
    interest = mean_float_return(delays, BANK_APY)
    gap = DEBIT_REWARD - CREDIT_REWARD
    print(f"{len(delays)} purchases; {min(delays)}–{max(delays)} days of float")
    print(f"Mean float: {mean(delays):.4f} days")
    print(f"Effective credit benefit: {CREDIT_REWARD + interest:.4%}")
    print(f"Debit advantage: {(gap - interest) * 100:.4f} percentage points")
    print(f"Break-even bank APY: {break_even_apy(delays, gap):.4%}")
    print(f"Break-even credit cash back: {DEBIT_REWARD - interest:.4%}")
    print(f"Break-even float: {APY_DAY_BASIS * log1p(gap) / log1p(BANK_APY):.2f} days")
    earlier = holding_periods(YEAR, repayment_day=25)
    print(f"Next-month 25th: {mean(earlier):.4f} days; "
          f"{CREDIT_REWARD + mean_float_return(earlier, BANK_APY):.4%} credit benefit")


if __name__ == "__main__":
    main()
