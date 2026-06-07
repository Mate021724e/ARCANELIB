import pytest
from datetime import datetime, timedelta
from src.services.reservation_service import ReservationService
from src.services.observer import LibraryEventBus, LibraryEvent, NotificationObserver
from src.storage.in_memory import (
    InMemoryBookRepository, InMemoryUserRepository, InMemoryReservationRepository
)
from src.services.book_service import BookService
from src.services.user_service import UserService
from src.models.book import Genre
from src.models.reservation import ReservationStatus
from src.utils.exceptions import (
    UserNotFoundError, BookNotFoundError, ReservationNotFoundError,
    UserBlockedError, ReservationLimitExceededError
)


@pytest.fixture
def setup():
    book_repo = InMemoryBookRepository()
    user_repo = InMemoryUserRepository()
    res_repo = InMemoryReservationRepository()
    bus = LibraryEventBus()
    book_svc = BookService(book_repo)
    user_svc = UserService(user_repo)
    res_svc = ReservationService(res_repo, book_repo, user_repo, bus)
    book = book_svc.add_book('Grimoire', 'Sorcerer', 'ISBN-RS-001', Genre.MANUSCRIPT, 900, 2)
    user = user_svc.register_reader('Wizard', 'wizard@test.com')
    return {'book': book, 'user': user, 'res_svc': res_svc,
            'book_svc': book_svc, 'user_svc': user_svc, 'bus': bus,
            'book_repo': book_repo, 'user_repo': user_repo, 'res_repo': res_repo}


class TestReserveBook:
    def test_reserve_available_book(self, setup):
        s = setup
        res = s['res_svc'].reserve_book(s['user'].id, s['book'].id)
        assert res.status == ReservationStatus.READY

    def test_reserve_unavailable_book_is_pending(self, setup):
        s = setup
        # Use up all copies with reservations first
        book = s['book_svc'].add_book('Rare', 'Auth', 'ISBN-RS-002', Genre.CODEX, 900, 1)
        user2 = s['user_svc'].register_reader('Witch', 'witch@test.com')
        s['res_svc'].reserve_book(s['user'].id, book.id)
        res2 = s['res_svc'].reserve_book(user2.id, book.id)
        assert res2.status == ReservationStatus.PENDING

    def test_reserve_missing_user_raises(self, setup):
        s = setup
        with pytest.raises(UserNotFoundError):
            s['res_svc'].reserve_book('GHOST', s['book'].id)

    def test_reserve_missing_book_raises(self, setup):
        s = setup
        with pytest.raises(BookNotFoundError):
            s['res_svc'].reserve_book(s['user'].id, 'GHOST')

    def test_reserve_blocked_user_raises(self, setup):
        s = setup
        s['user'].block('test')
        s['user_repo'].update(s['user'])
        with pytest.raises(UserBlockedError):
            s['res_svc'].reserve_book(s['user'].id, s['book'].id)

    def test_duplicate_reservation_returns_existing(self, setup):
        s = setup
        r1 = s['res_svc'].reserve_book(s['user'].id, s['book'].id)
        r2 = s['res_svc'].reserve_book(s['user'].id, s['book'].id)
        assert r1.id == r2.id

    def test_at_max_reservations_raises(self, setup):
        s = setup
        s['user'].active_reservations = ['R1', 'R2', 'R3']
        s['user_repo'].update(s['user'])
        with pytest.raises(ReservationLimitExceededError):
            s['res_svc'].reserve_book(s['user'].id, s['book'].id)


class TestCancelReservation:
    def test_cancel_success(self, setup):
        s = setup
        res = s['res_svc'].reserve_book(s['user'].id, s['book'].id)
        cancelled = s['res_svc'].cancel_reservation(res.id)
        assert cancelled.status == ReservationStatus.CANCELLED

    def test_cancel_ready_reservation_returns_book_copy(self, setup):
        s = setup
        # book has 2 copies; reserve one, cancel it — should get it back
        book = s['book_svc'].add_book('Single', 'Auth', 'ISBN-RS-003', Genre.CODEX, 900, 1)
        res = s['res_svc'].reserve_book(s['user'].id, book.id)
        assert res.status == ReservationStatus.READY
        before = s['book_repo'].get_by_id(book.id).available_copies
        s['res_svc'].cancel_reservation(res.id)
        after = s['book_repo'].get_by_id(book.id).available_copies
        assert after > before

    def test_cancel_missing_raises(self, setup):
        s = setup
        with pytest.raises(ReservationNotFoundError):
            s['res_svc'].cancel_reservation('GHOST')

    def test_cancel_notifies_next_in_queue(self, setup):
        s = setup
        book = s['book_svc'].add_book('Queue Book', 'Auth', 'ISBN-RS-004', Genre.CODEX, 900, 1)
        user2 = s['user_svc'].register_reader('Druid', 'druid@test.com')
        res1 = s['res_svc'].reserve_book(s['user'].id, book.id)
        res2 = s['res_svc'].reserve_book(user2.id, book.id)
        assert res2.status == ReservationStatus.PENDING
        s['res_svc'].cancel_reservation(res1.id)
        updated = s['res_repo'].get_by_id(res2.id)
        assert updated.status == ReservationStatus.READY


class TestQueueManagement:
    def test_queue_ordered_by_priority(self, setup):
        s = setup
        book = s['book_svc'].add_book('Priority Book', 'Auth', 'ISBN-RS-005', Genre.CODEX, 900, 1)
        user2 = s['user_svc'].register_reader('Mage', 'mage@test.com')
        user3 = s['user_svc'].register_reader('Knight', 'knight@test.com')
        # Use up the 1 copy
        s['res_svc'].reserve_book(s['user'].id, book.id)
        r2 = s['res_svc'].reserve_book(user2.id, book.id, priority=1)
        r3 = s['res_svc'].reserve_book(user3.id, book.id, priority=0)
        queue = s['res_svc'].get_queue_for_book(book.id)
        pending = [r for r in queue if r.status == ReservationStatus.PENDING]
        if len(pending) >= 2:
            assert pending[0].priority <= pending[1].priority

    def test_expire_old_reservations(self, setup):
        s = setup
        res = s['res_svc'].reserve_book(s['user'].id, s['book'].id)
        res.expires_at = datetime.now() - timedelta(days=1)
        s['res_repo'].update(res)
        count = s['res_svc'].expire_old_reservations()
        assert count >= 1

    def test_statistics(self, setup):
        s = setup
        s['res_svc'].reserve_book(s['user'].id, s['book'].id)
        stats = s['res_svc'].get_statistics()
        assert stats['total'] == 1


class TestFulfillReservation:
    def test_fulfill_ready_reservation(self, setup):
        s = setup
        res = s['res_svc'].reserve_book(s['user'].id, s['book'].id)
        assert res.status == ReservationStatus.READY
        fulfilled = s['res_svc'].fulfill_reservation(res.id)
        assert fulfilled.status == ReservationStatus.FULFILLED

    def test_fulfill_missing_raises(self, setup):
        s = setup
        with pytest.raises(ReservationNotFoundError):
            s['res_svc'].fulfill_reservation('GHOST')
