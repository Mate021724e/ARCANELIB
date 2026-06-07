import pytest
from src.models.user import User, UserRole, UserStatus
from datetime import datetime


def make_user(**kwargs):
    defaults = dict(id='U1', name='Alice', email='alice@test.com', role=UserRole.READER)
    defaults.update(kwargs)
    return User(**defaults)


class TestUserCreation:
    def test_default_status_active(self):
        u = make_user()
        assert u.status == UserStatus.ACTIVE

    def test_default_empty_loans(self):
        u = make_user()
        assert u.active_loans == []

    def test_default_zero_fines(self):
        u = make_user()
        assert u.unpaid_fines == 0.0


class TestUserCanBorrow:
    def test_active_user_can_borrow(self):
        u = make_user()
        assert u.can_borrow() is True

    def test_blocked_user_cannot_borrow(self):
        u = make_user()
        u.block("test")
        assert u.can_borrow() is False

    def test_user_at_max_loans_cannot_borrow(self):
        u = make_user()
        u.active_loans = ['L1', 'L2', 'L3', 'L4', 'L5']
        assert u.can_borrow() is False

    def test_user_with_high_fines_cannot_borrow(self):
        u = make_user()
        u.unpaid_fines = 100.0
        assert u.can_borrow() is False


class TestUserCanReserve:
    def test_active_user_can_reserve(self):
        u = make_user()
        assert u.can_reserve() is True

    def test_at_max_reservations_cannot_reserve(self):
        u = make_user()
        u.active_reservations = ['R1', 'R2', 'R3']
        assert u.can_reserve() is False


class TestUserBlock:
    def test_block_sets_status(self):
        u = make_user()
        u.block("overdue fines")
        assert u.status == UserStatus.BLOCKED

    def test_block_sets_reason(self):
        u = make_user()
        u.block("overdue fines")
        assert u.block_reason == "overdue fines"

    def test_block_sets_timestamp(self):
        u = make_user()
        u.block("test")
        assert u.blocked_at is not None

    def test_unblock_restores_active(self):
        u = make_user()
        u.block("test")
        u.unblock()
        assert u.status == UserStatus.ACTIVE

    def test_unblock_clears_reason(self):
        u = make_user()
        u.block("test")
        u.unblock()
        assert u.block_reason is None

    def test_is_blocked(self):
        u = make_user()
        u.block("reason")
        assert u.is_blocked() is True


class TestUserFines:
    def test_add_fine_increases_total(self):
        u = make_user()
        u.add_fine(5.0)
        assert u.total_fines == 5.0
        assert u.unpaid_fines == 5.0

    def test_pay_fine_reduces_unpaid(self):
        u = make_user()
        u.add_fine(10.0)
        paid = u.pay_fine(6.0)
        assert paid == 6.0
        assert u.unpaid_fines == 4.0

    def test_pay_fine_capped_at_unpaid(self):
        u = make_user()
        u.add_fine(5.0)
        paid = u.pay_fine(100.0)
        assert paid == 5.0
        assert u.unpaid_fines == 0.0

    def test_pay_all_fines(self):
        u = make_user()
        u.add_fine(10.0)
        u.add_fine(5.0)
        paid = u.pay_all_fines()
        assert paid == 15.0
        assert u.unpaid_fines == 0.0

    def test_add_negative_fine_ignored(self):
        u = make_user()
        u.add_fine(-5.0)
        assert u.total_fines == 0.0


class TestUserLoans:
    def test_add_loan(self):
        u = make_user()
        u.add_loan('L1')
        assert 'L1' in u.active_loans

    def test_add_duplicate_loan_ignored(self):
        u = make_user()
        u.add_loan('L1')
        u.add_loan('L1')
        assert u.active_loans.count('L1') == 1

    def test_remove_loan(self):
        u = make_user()
        u.add_loan('L1')
        u.remove_loan('L1')
        assert 'L1' not in u.active_loans

    def test_remove_nonexistent_loan_safe(self):
        u = make_user()
        u.remove_loan('NONEXISTENT')  # should not raise


class TestUserReservations:
    def test_add_reservation(self):
        u = make_user()
        u.add_reservation('R1')
        assert 'R1' in u.active_reservations

    def test_remove_reservation(self):
        u = make_user()
        u.add_reservation('R1')
        u.remove_reservation('R1')
        assert 'R1' not in u.active_reservations


class TestUserModelEdgeCases:
    def test_suspend_sets_status(self):
        from src.models.user import User, UserRole, UserStatus
        u = User(id='u-susp-1', name='X', email='x@x.com', role=UserRole.READER)
        u.suspend()
        assert u.status == UserStatus.SUSPENDED

    def test_user_hash(self):
        from src.models.user import User, UserRole
        u = User(id='u-hash-1', name='X', email='x@x.com', role=UserRole.READER)
        assert hash(u) == hash('u-hash-1')

    def test_user_repr(self):
        from src.models.user import User, UserRole
        u = User(id='u-repr-1', name='Test', email='t@t.com', role=UserRole.READER)
        r = repr(u)
        assert 'u-repr-1' in r
        assert 'Test' in r
