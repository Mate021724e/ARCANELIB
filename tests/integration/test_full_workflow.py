import pytest
from datetime import datetime, timedelta
from src.storage.in_memory import (
    InMemoryBookRepository, InMemoryUserRepository,
    InMemoryLoanRepository, InMemoryReservationRepository
)
from src.services.book_service import BookService
from src.services.user_service import UserService
from src.services.loan_service import LoanService
from src.services.reservation_service import ReservationService
from src.services.fine_strategies import StandardFineStrategy, ProgressiveFineStrategy
from src.services.observer import LibraryEventBus, LibraryEvent, NotificationObserver, AuditObserver
from src.models.book import Genre
from src.models.loan import LoanStatus
from src.models.reservation import ReservationStatus
from src.utils.exceptions import BookNotAvailableError, UserBlockedError


@pytest.fixture
def library():
    book_repo = InMemoryBookRepository()
    user_repo = InMemoryUserRepository()
    loan_repo = InMemoryLoanRepository()
    res_repo = InMemoryReservationRepository()
    bus = LibraryEventBus()
    strategy = StandardFineStrategy()
    return {
        'books': BookService(book_repo),
        'users': UserService(user_repo),
        'loans': LoanService(loan_repo, book_repo, user_repo, strategy, bus),
        'reservations': ReservationService(res_repo, book_repo, user_repo, bus),
        'bus': bus,
        'book_repo': book_repo,
        'user_repo': user_repo,
        'loan_repo': loan_repo,
        'res_repo': res_repo,
    }


class TestBorrowReturnCycle:
    def test_complete_borrow_return_cycle(self, library):
        lib = library
        book = lib['books'].add_book('Codex', 'Sage', 'ISBN-INT-001', Genre.CODEX, 1100, 1)
        user = lib['users'].register_reader('Scholar', 'scholar@test.com')
        loan = lib['loans'].borrow_book(user.id, book.id)
        assert loan.status == LoanStatus.ACTIVE
        returned = lib['loans'].return_book(loan.id)
        assert returned.status == LoanStatus.RETURNED
        assert lib['book_repo'].get_by_id(book.id).available_copies == 1

    def test_borrow_extend_return(self, library):
        lib = library
        book = lib['books'].add_book('Tome', 'Wizard', 'ISBN-INT-002', Genre.MANUSCRIPT, 800, 2)
        user = lib['users'].register_reader('Reader', 'reader@test.com')
        loan = lib['loans'].borrow_book(user.id, book.id)
        original_due = loan.due_date
        lib['loans'].extend_loan(loan.id, 14)
        updated = lib['loans'].get_loan(loan.id)
        assert updated.due_date > original_due
        lib['loans'].return_book(loan.id)
        assert lib['loans'].get_loan(loan.id).status == LoanStatus.RETURNED

    def test_multiple_users_borrow_same_book(self, library):
        lib = library
        book = lib['books'].add_book('Popular', 'Famous', 'ISBN-INT-003', Genre.FICTION, 2020, 3)
        u1 = lib['users'].register_reader('U1', 'u1@test.com')
        u2 = lib['users'].register_reader('U2', 'u2@test.com')
        u3 = lib['users'].register_reader('U3', 'u3@test.com')
        lib['loans'].borrow_book(u1.id, book.id)
        lib['loans'].borrow_book(u2.id, book.id)
        lib['loans'].borrow_book(u3.id, book.id)
        assert lib['book_repo'].get_by_id(book.id).available_copies == 0

    def test_overdue_fine_is_applied(self, library):
        lib = library
        book = lib['books'].add_book('Old Scroll', 'Scribe', 'ISBN-INT-004', Genre.CODEX, 500, 1)
        user = lib['users'].register_reader('Debtor', 'debtor@test.com')
        loan = lib['loans'].borrow_book(user.id, book.id)
        loan.due_date = datetime.now() - timedelta(days=10)
        lib['loan_repo'].update(loan)
        returned = lib['loans'].return_book(loan.id)
        assert returned.fine_amount > 0

    def test_return_publishes_book_available(self, library):
        lib = library
        obs = NotificationObserver()
        lib['bus'].subscribe(LibraryEvent.BOOK_AVAILABLE, obs)
        book = lib['books'].add_book('Solo', 'Auth', 'ISBN-INT-004B', Genre.FICTION, 2020, 1)
        user = lib['users'].register_reader('Solo', 'solo@test.com')
        loan = lib['loans'].borrow_book(user.id, book.id)
        lib['loans'].return_book(loan.id)
        assert len(obs.get_notifications()) == 1


class TestReservationWorkflow:
    def test_reserve_and_fulfill(self, library):
        lib = library
        book = lib['books'].add_book('Spell Book', 'Mage', 'ISBN-INT-005', Genre.MANUSCRIPT, 700, 1)
        user = lib['users'].register_reader('Spellcaster', 'spell@test.com')
        res = lib['reservations'].reserve_book(user.id, book.id)
        assert res.status == ReservationStatus.READY
        fulfilled = lib['reservations'].fulfill_reservation(res.id)
        assert fulfilled.status == ReservationStatus.FULFILLED

    def test_queue_cascade_on_cancel(self, library):
        lib = library
        book = lib['books'].add_book('Unique Tome', 'Author', 'ISBN-INT-006', Genre.CODEX, 1000, 1)
        u1 = lib['users'].register_reader('First', 'first@test.com')
        u2 = lib['users'].register_reader('Second', 'second@test.com')
        res1 = lib['reservations'].reserve_book(u1.id, book.id)
        res2 = lib['reservations'].reserve_book(u2.id, book.id)
        assert res1.status == ReservationStatus.READY
        assert res2.status == ReservationStatus.PENDING
        lib['reservations'].cancel_reservation(res1.id)
        updated = lib['res_repo'].get_by_id(res2.id)
        assert updated.status == ReservationStatus.READY

    def test_cancel_reservation_frees_book(self, library):
        lib = library
        book = lib['books'].add_book('Free Tome', 'Auth', 'ISBN-INT-007', Genre.FICTION, 2020, 1)
        user = lib['users'].register_reader('Canceller', 'cancel@test.com')
        res = lib['reservations'].reserve_book(user.id, book.id)
        assert lib['book_repo'].get_by_id(book.id).available_copies == 0
        lib['reservations'].cancel_reservation(res.id)
        assert lib['book_repo'].get_by_id(book.id).available_copies == 1

    def test_expire_old_reservations(self, library):
        lib = library
        book = lib['books'].add_book('Expiry Book', 'Auth', 'ISBN-INT-007B', Genre.FICTION, 2020, 1)
        user = lib['users'].register_reader('Lazy', 'lazy@test.com')
        res = lib['reservations'].reserve_book(user.id, book.id)
        res.expires_at = datetime.now() - timedelta(hours=1)
        lib['res_repo'].update(res)
        count = lib['reservations'].expire_old_reservations()
        assert count >= 1


class TestObserverIntegration:
    def test_events_are_fired(self, library):
        lib = library
        audit = AuditObserver()
        lib['bus'].subscribe(LibraryEvent.BOOK_BORROWED, audit)
        lib['bus'].subscribe(LibraryEvent.BOOK_RETURNED, audit)
        book = lib['books'].add_book('Event Book', 'Auth', 'ISBN-INT-008', Genre.SCIENCE, 2020, 1)
        user = lib['users'].register_reader('Observer', 'obs@test.com')
        loan = lib['loans'].borrow_book(user.id, book.id)
        lib['loans'].return_book(loan.id)
        log = audit.get_log()
        assert any('book_borrowed' in e for e in log)
        assert any('book_returned' in e for e in log)

    def test_reservation_notify_observer(self, library):
        lib = library
        from src.services.observer import ReservationNotifyObserver
        notifier = ReservationNotifyObserver()
        lib['bus'].subscribe(LibraryEvent.RESERVATION_READY, notifier)
        book = lib['books'].add_book('Notify Book', 'Auth', 'ISBN-INT-009', Genre.HISTORY, 2020, 1)
        user = lib['users'].register_reader('Waiter', 'wait@test.com')
        lib['reservations'].reserve_book(user.id, book.id)
        assert len(notifier.get_pending()) == 1


class TestFineStrategySwitch:
    def test_strategy_switch_affects_fines(self, library):
        lib = library
        book = lib['books'].add_book('Ancient Vol', 'Anc', 'ISBN-INT-010', Genre.CODEX, 200, 2)
        u1 = lib['users'].register_reader('P1', 'p1@test.com')
        u2 = lib['users'].register_reader('P2', 'p2@test.com')
        loan1 = lib['loans'].borrow_book(u1.id, book.id)
        loan1.due_date = datetime.now() - timedelta(days=10)
        lib['loan_repo'].update(loan1)
        fine_standard = lib['loans'].calculate_fine(loan1.id)
        lib['loans'].set_fine_strategy(ProgressiveFineStrategy())
        loan2 = lib['loans'].borrow_book(u2.id, book.id)
        loan2.due_date = datetime.now() - timedelta(days=10)
        lib['loan_repo'].update(loan2)
        fine_progressive = lib['loans'].calculate_fine(loan2.id)
        assert fine_standard != fine_progressive


class TestLibrarianWorkflow:
    def test_librarian_block_and_unblock_user(self, library):
        lib = library
        librarian = lib['users'].register_librarian('Keeper', 'keeper@test.com')
        reader = lib['users'].register_reader('Trouble', 'trouble@test.com')
        lib['users'].block_user(reader.id, 'Late returns', librarian.id)
        assert lib['user_repo'].get_by_id(reader.id).is_blocked()
        lib['users'].unblock_user(reader.id, librarian.id)
        assert lib['user_repo'].get_by_id(reader.id).is_active()

    def test_library_statistics(self, library):
        lib = library
        lib['users'].register_reader('R1', 'r1@test.com')
        lib['users'].register_librarian('L1', 'l1@test.com')
        book = lib['books'].add_book('Stats Book', 'Auth', 'ISBN-INT-011', Genre.FICTION, 2020, 5)
        stats_books = lib['books'].get_statistics()
        assert stats_books['total_books'] == 1
        assert stats_books['total_copies'] == 5
        stats_users = lib['users'].get_statistics()
        assert stats_users['total'] == 2

    def test_process_overdue_returns_count(self, library):
        lib = library
        book = lib['books'].add_book('Overdue B', 'A', 'ISBN-INT-012', Genre.FICTION, 2020, 1)
        user = lib['users'].register_reader('Latecomer', 'late@test.com')
        loan = lib['loans'].borrow_book(user.id, book.id)
        loan.due_date = datetime.now() - timedelta(days=5)
        lib['loan_repo'].update(loan)
        count = lib['loans'].process_overdue_fines()
        assert count >= 1
