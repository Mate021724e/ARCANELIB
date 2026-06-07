import pytest
from src.models.loan import Loan, LoanStatus
from src.services.fine_strategies import (
    StandardFineStrategy, ProgressiveFineStrategy, FlatFineStrategy,
    WeeklyFineStrategy, GracePeriodFineStrategy, ZeroToleranceFineStrategy
)
from datetime import datetime, timedelta


def now():
    return datetime.now()


def overdue_loan(days_overdue=5):
    current = now()
    due = current - timedelta(days=days_overdue)
    borrowed = due - timedelta(days=14)
    return Loan(id='L1', user_id='U1', book_id='B1', borrowed_at=borrowed, due_date=due)


def not_overdue_loan():
    current = now()
    return Loan(id='L1', user_id='U1', book_id='B1',
                borrowed_at=current - timedelta(days=5),
                due_date=current + timedelta(days=5))


class TestStandardFineStrategy:
    def test_zero_for_not_overdue(self):
        s = StandardFineStrategy()
        assert s.calculate(not_overdue_loan()) == 0.0

    def test_calculates_daily_rate(self):
        s = StandardFineStrategy()
        loan = overdue_loan(5)
        assert s.calculate(loan) == 2.50

    def test_single_day_overdue(self):
        s = StandardFineStrategy()
        assert s.calculate(overdue_loan(1)) == 0.50

    def test_name(self):
        s = StandardFineStrategy()
        assert 'Standard' in s.get_name()

    def test_large_overdue(self):
        s = StandardFineStrategy()
        loan = overdue_loan(100)
        assert s.calculate(loan) == 50.0


class TestProgressiveFineStrategy:
    def test_zero_not_overdue(self):
        s = ProgressiveFineStrategy()
        assert s.calculate(not_overdue_loan()) == 0.0

    def test_within_threshold(self):
        s = ProgressiveFineStrategy()
        loan = overdue_loan(3)
        assert s.calculate(loan) == 1.50

    def test_beyond_threshold_escalates(self):
        s = ProgressiveFineStrategy()
        loan = overdue_loan(10)
        base = 7 * 0.50
        extra = 3 * 0.50 * 2.0
        assert s.calculate(loan) == round(base + extra, 2)

    def test_name(self):
        assert 'Progressive' in ProgressiveFineStrategy().get_name()

    def test_exactly_at_threshold(self):
        s = ProgressiveFineStrategy()
        loan = overdue_loan(7)
        assert s.calculate(loan) == 3.50


class TestFlatFineStrategy:
    def test_flat_fee_when_overdue(self):
        s = FlatFineStrategy()
        assert s.calculate(overdue_loan(1)) == 5.00

    def test_flat_fee_same_regardless_of_days(self):
        s = FlatFineStrategy()
        assert s.calculate(overdue_loan(100)) == 5.00

    def test_zero_not_overdue(self):
        s = FlatFineStrategy()
        assert s.calculate(not_overdue_loan()) == 0.0

    def test_name(self):
        assert 'Flat' in FlatFineStrategy().get_name()


class TestWeeklyFineStrategy:
    def test_one_day_overdue_is_one_week(self):
        s = WeeklyFineStrategy()
        assert s.calculate(overdue_loan(1)) == 2.00

    def test_seven_days_is_one_week(self):
        s = WeeklyFineStrategy()
        assert s.calculate(overdue_loan(7)) == 2.00

    def test_eight_days_is_two_weeks(self):
        s = WeeklyFineStrategy()
        assert s.calculate(overdue_loan(8)) == 4.00

    def test_zero_not_overdue(self):
        s = WeeklyFineStrategy()
        assert s.calculate(not_overdue_loan()) == 0.0

    def test_name(self):
        assert 'Weekly' in WeeklyFineStrategy().get_name()


class TestGracePeriodFineStrategy:
    def test_within_grace_no_fine(self):
        s = GracePeriodFineStrategy()
        assert s.calculate(overdue_loan(2)) == 0.0

    def test_exactly_at_grace_no_fine(self):
        s = GracePeriodFineStrategy()
        assert s.calculate(overdue_loan(3)) == 0.0

    def test_beyond_grace_charges(self):
        s = GracePeriodFineStrategy()
        loan = overdue_loan(6)
        assert s.calculate(loan) == round(3 * 0.75, 2)

    def test_name(self):
        assert 'Grace' in GracePeriodFineStrategy().get_name()


class TestZeroToleranceFineStrategy:
    def test_daily_rate_1(self):
        s = ZeroToleranceFineStrategy()
        assert s.calculate(overdue_loan(5)) == 5.00

    def test_zero_not_overdue(self):
        s = ZeroToleranceFineStrategy()
        assert s.calculate(not_overdue_loan()) == 0.0

    def test_name(self):
        assert 'Zero' in ZeroToleranceFineStrategy().get_name()


class TestStrategySwitch:
    def test_all_strategies_implement_interface(self):
        strategies = [
            StandardFineStrategy(), ProgressiveFineStrategy(), FlatFineStrategy(),
            WeeklyFineStrategy(), GracePeriodFineStrategy(), ZeroToleranceFineStrategy()
        ]
        loan = overdue_loan(10)
        for s in strategies:
            fine = s.calculate(loan)
            assert isinstance(fine, float)
            assert fine >= 0
            assert isinstance(s.get_name(), str)
