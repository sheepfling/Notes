from math import log1p
from pathlib import Path
from statistics import mean

import pytest

from notes.personal_finance.cashback_chart import chart_svg
from notes.personal_finance.cashback_float import (
    APY_DAY_BASIS,
    break_even_apy,
    holding_periods,
    mean_float_return,
)


def test_month_end_calendar_includes_all_days_and_rolls_over() -> None:
    delays = holding_periods(2027)
    assert len(delays) == 365
    assert delays[:31] == tuple(range(58, 27, -1))
    assert delays[31:59] == tuple(range(58, 30, -1))
    assert delays[-31:] == tuple(range(61, 30, -1))
    assert mean(delays) == pytest.approx(45.12602739726)


def test_leap_day_contributes_an_extra_purchase() -> None:
    delays = holding_periods(2028)
    assert len(delays) == 366
    assert delays[30:32] == (29, 59)
    assert delays[59] == 31


def test_25th_repayment_is_earlier() -> None:
    earlier = holding_periods(2027, repayment_day=25)
    assert earlier[:31] == tuple(range(55, 24, -1))
    assert mean_float_return(earlier, 0.04) < mean_float_return(holding_periods(2027), 0.04)


def test_annual_results_and_break_even() -> None:
    delays = holding_periods(2027)
    assert mean_float_return(delays, 0.0) == 0.0
    assert mean_float_return(delays, 0.04) == pytest.approx(0.004861199122416)
    root = break_even_apy(delays, 0.01)
    assert root == pytest.approx(0.083793674226723)
    assert mean_float_return(delays, root) == pytest.approx(0.01, abs=1e-14)
    days = APY_DAY_BASIS * log1p(0.01) / log1p(0.04)
    assert max(delays) < days


def test_break_even_with_uneven_delays() -> None:
    delays = (1, 45)
    assert mean_float_return(delays, break_even_apy(delays, 0.13)) == pytest.approx(0.13)


def test_fixed_day_must_exist_in_every_month() -> None:
    with pytest.raises(ValueError, match="between 1 and 28"):
        holding_periods(2027, repayment_day=29)


def test_published_chart_matches_the_calendar_model() -> None:
    chart = Path(__file__).resolve().parents[2] / "notes/personal_finance/cashback-by-purchase-date.svg"
    assert chart.read_text(encoding="utf-8") == chart_svg()
