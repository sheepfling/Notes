from math import log1p
from pathlib import Path
from statistics import mean

import pytest

from notes.personal_finance.cashback_chart import chart_svg
from notes.personal_finance.cashback_float import (
    APY_DAY_BASIS,
    break_even_apy,
    holding_periods,
    july_comparison_tables,
    mean_float_return,
    print_tables,
)

from notes.personal_finance.cashback_regions import cutoff_contours, side_debit_edges, winner_slices, winner_volume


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


def test_report_reproduces_sensitivity_tables(capsys: pytest.CaptureFixture[str]) -> None:
    print_tables(holding_periods(2027))
    rows = capsys.readouterr().out.splitlines()
    assert "| 45 | $0.48 | $2.48 | $3.00 |" in rows
    assert "| 31 | 30 | 45.0 days | 2.4848% |" in rows
    assert "| $36,500 | $1,095.00 | $907.43 | $187.57 |" in rows
    assert "| 8.3794% | 3.0000% |" in rows


def test_july_comparison_cutoffs_and_published_values() -> None:
    grid, examples = july_comparison_tables()
    assert "| 0.50% | None | None | None | None | All dates |" in grid
    assert "| 4.00% | None | None | July 15 | All dates | All dates |" in grid
    assert "| 8.00% | None | July 14 | All dates | All dates | All dates |" in grid
    assert "July 1 · 61 days | July 16 · 46 days | July 31 · 31 days" in examples
    assert "| 4.00% | 2.50% | $3.158 | $2.996 | $2.834 |" in examples
    note = Path(__file__).resolve().parents[2] / "notes/personal_finance/debit-vs-credit-float.md"
    prose = note.read_text(encoding="utf-8")
    assert grid in prose
    assert examples in prose


def test_published_winner_figures_match_generator() -> None:
    folder = Path(__file__).resolve().parents[2] / "notes/personal_finance"
    assert (folder / "cashback-winner-slices.svg").read_text(encoding="utf-8") == winner_slices()
    assert (folder / "cashback-cutoff-contours.svg").read_text(encoding="utf-8") == cutoff_contours()


def test_volume_matches_the_published_figure() -> None:
    folder = Path(__file__).resolve().parents[2] / "notes/personal_finance"
    assert (folder / "cashback-winner-volume.svg").read_text(encoding="utf-8") == winner_volume()
    assert "Jul 15 · 48%" in cutoff_contours()


def test_volume_side_preserves_zero_credit_kink() -> None:
    early_interest = mean_float_return((61,), 0.10)
    edges = side_debit_edges(0.10)
    assert edges == pytest.approx((0.01, early_interest, 0.03))
    # Interpolation from the kink yields the same cutoff as the 2% slice.
    interpolated = (0.02 - edges[1]) * (0.03 - early_interest) / (edges[2] - edges[1])
    assert interpolated == pytest.approx(0.02 - early_interest)
