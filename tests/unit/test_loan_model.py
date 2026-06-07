import pytest
from src.models.loan import Loan, LoanStatus
from datetime import datetime, timedelta


def make_loan(**kwargs):
    now = datetime(2024, 1, 1, 12, 0)
    defaults = dict(id='LN1', user_id='U1', book_id='B1', borrowed_at=now)
    defaults.update(kwargs)
    return Loan(**defaults)


class TestLoanCreation:
    def test_default_due_date_14_days(self):
        now = datetime(2024, 1, 1)
        loan = make_loan(borrowed_at=now)
        assert loan.due_date == now + timedelta(days=14)

    def test_default_status_active(self):
        loan = make_loan()
        assert loan.status == LoanStatus.ACTIVE

    def test_default_fine_zero(self):
        loan = make_loan()
        assert loan.fine_amount == 0.0


class TestLoanOverdue:
    def test_not_overdue_before_due_date(self):
        now = datetime(2024, 1, 1)
        loan = make_loan(borrowed_at=now)
        assert loan.is_overdue(now + timedelta(days=5)) is False

    def test_overdue_after_due_date(self):
        now = datetime(2024, 1, 1)
        loan = make_loan(borrowed_at=now)
        assert loan.is_overdue(now + timedelta(days=20)) is True

    def test_days_overdue_calculation(self):
        now = datetime(2024, 1, 1)
        loan = make_loan(borrowed_at=now)
        check = now + timedelta(days=17)
        assert loan.days_overdue(check) == 3

    def test_days_overdue_zero_if_not_overdue(self):
        now = datetime(2024, 1, 1)
        loan = make_loan(borrowed_at=now)
        assert loan.days_overdue(now + timedelta(days=5)) == 0

    def test_days_until_due(self):
        now = datetime(2024, 1, 1)
        loan = make_loan(borrowed_at=now)
        assert loan.days_until_due(now + timedelta(days=3)) == 11

    def test_returned_loan_not_overdue(self):
        now = datetime(2024, 1, 1)
        loan = make_loan(borrowed_at=now)
        loan.mark_returned()
        assert loan.is_overdue(now + timedelta(days=30)) is False


class TestLoanExtension:
    def test_can_extend_active_loan(self):
        loan = make_loan()
        assert loan.can_extend() is True

    def test_extend_adds_days(self):
        now = datetime(2024, 1, 1)
        loan = make_loan(borrowed_at=now)
        original_due = loan.due_date
        loan.extend(7)
        assert loan.due_date == original_due + timedelta(days=7)

    def test_extend_increments_counter(self):
        loan = make_loan()
        loan.extend()
        assert loan.extended_count == 1

    def test_cannot_extend_beyond_max(self):
        loan = make_loan()
        loan.extend()
        loan.extend()
        assert loan.can_extend() is False
        assert loan.extend() is False

    def test_extend_returns_true(self):
        loan = make_loan()
        assert loan.extend() is True


class TestLoanReturn:
    def test_mark_returned_sets_status(self):
        loan = make_loan()
        loan.mark_returned()
        assert loan.status == LoanStatus.RETURNED

    def test_mark_returned_sets_timestamp(self):
        loan = make_loan()
        t = datetime(2024, 2, 1)
        loan.mark_returned(t)
        assert loan.returned_at == t


class TestLoanFine:
    def test_apply_fine_accumulates(self):
        loan = make_loan()
        loan.apply_fine(5.0)
        loan.apply_fine(3.0)
        assert loan.fine_amount == 8.0


class TestLoanEquality:
    def test_equal_by_id(self):
        l1 = make_loan(id='X')
        l2 = make_loan(id='X')
        assert l1 == l2

    def test_not_equal_non_loan(self):
        loan = make_loan()
        assert loan != 'nope'


class TestLoanEdgeCases:
    def test_mark_lost_sets_status(self):
        from src.models.loan import Loan, LoanStatus
        loan = Loan(id='l-lost-1', user_id='u1', book_id='b1')
        loan.mark_lost()
        assert loan.status == LoanStatus.LOST

    def test_loan_hash(self):
        from src.models.loan import Loan
        loan = Loan(id='l-hash-1', user_id='u1', book_id='b1')
        assert hash(loan) == hash('l-hash-1')

    def test_loan_repr(self):
        from src.models.loan import Loan
        loan = Loan(id='l-repr-1', user_id='u1', book_id='b1')
        r = repr(loan)
        assert 'l-repr-1' in r
        assert 'u1' in r


class TestExceptionStrings:
    def test_loan_limit_exceeded_message(self):
        from src.utils.exceptions import LoanLimitExceededError
        e = LoanLimitExceededError('u-999')
        assert 'u-999' in str(e)

    def test_unpaid_fines_error_message(self):
        from src.utils.exceptions import UnpaidFinesError
        e = UnpaidFinesError('u-999', 75.5)
        assert '75.50' in str(e)
        assert 'u-999' in str(e)
