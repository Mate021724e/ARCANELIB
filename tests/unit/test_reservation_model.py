import pytest
from src.models.reservation import Reservation, ReservationStatus
from datetime import datetime, timedelta


def make_res(**kwargs):
    now = datetime(2024, 1, 1, 12, 0)
    defaults = dict(id='R1', user_id='U1', book_id='B1', created_at=now)
    defaults.update(kwargs)
    return Reservation(**defaults)


class TestReservationCreation:
    def test_default_status_pending(self):
        r = make_res()
        assert r.status == ReservationStatus.PENDING

    def test_default_expires_30_days(self):
        now = datetime(2024, 1, 1)
        r = make_res(created_at=now)
        assert r.expires_at == now + timedelta(days=30)

    def test_is_active_when_pending(self):
        r = make_res()
        assert r.is_active() is True


class TestReservationExpiry:
    def test_expired_after_expiry_date(self):
        now = datetime(2024, 1, 1)
        r = make_res(created_at=now)
        future = now + timedelta(days=31)
        assert r.is_expired(future) is True

    def test_not_expired_before_expiry(self):
        now = datetime(2024, 1, 1)
        r = make_res(created_at=now)
        assert r.is_expired(now + timedelta(days=5)) is False

    def test_fulfilled_not_expired(self):
        now = datetime(2024, 1, 1)
        r = make_res(created_at=now, status=ReservationStatus.FULFILLED)
        assert r.is_expired(now + timedelta(days=100)) is False


class TestReservationTransitions:
    def test_mark_ready(self):
        r = make_res()
        r.mark_ready()
        assert r.status == ReservationStatus.READY

    def test_fulfill_from_ready(self):
        r = make_res()
        r.mark_ready()
        result = r.fulfill()
        assert result is True
        assert r.status == ReservationStatus.FULFILLED

    def test_fulfill_from_pending_fails(self):
        r = make_res()
        result = r.fulfill()
        assert result is False

    def test_cancel_pending(self):
        r = make_res()
        result = r.cancel()
        assert result is True
        assert r.status == ReservationStatus.CANCELLED

    def test_cancel_fulfilled_fails(self):
        r = make_res()
        r.mark_ready()
        r.fulfill()
        assert r.cancel() is False

    def test_expire(self):
        r = make_res()
        r.expire()
        assert r.status == ReservationStatus.EXPIRED


class TestReservationOrdering:
    def test_lower_priority_sorts_first(self):
        r1 = make_res(id='R1', priority=0)
        r2 = make_res(id='R2', priority=1)
        assert r1 < r2

    def test_earlier_creation_sorts_first_same_priority(self):
        t1 = datetime(2024, 1, 1)
        t2 = datetime(2024, 1, 2)
        r1 = make_res(id='R1', priority=0, created_at=t1)
        r2 = make_res(id='R2', priority=0, created_at=t2)
        assert r1 < r2


class TestReservationHash:
    def test_hash(self):
        from src.models.reservation import Reservation
        res = Reservation(id='r-hash-1', user_id='u1', book_id='b1')
        assert hash(res) == hash('r-hash-1')
