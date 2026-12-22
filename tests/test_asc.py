import pytest

from asc import Spend, asc_credit


def test_qre_counts_65pct_contract():
    assert Spend(wages=100, supplies=10, contract_research=100).qre() == pytest.approx(175)


def test_startup_rate_6pct():
    assert asc_credit(1_000_000, [0, 0, 0]) == pytest.approx(60_000)


def test_one_zero_year_uses_6pct():
    assert asc_credit(1_000_000, [500_000, 0, 800_000]) == pytest.approx(60_000)


def test_full_history_14pct():
    # base = 0.5 * 600k = 300k, credit = 14% * 700k
    assert asc_credit(1_000_000, [600_000, 600_000, 600_000]) == pytest.approx(98_000)


def test_floor_zero():
    assert asc_credit(100, [10_000, 10_000, 10_000]) == 0


def test_280c_reduction():
    assert asc_credit(1_000_000, [0, 0, 0], reduced_280c=True) == pytest.approx(47_400)


def test_negative_rejected():
    with pytest.raises(ValueError):
        asc_credit(-1, [0, 0, 0])
