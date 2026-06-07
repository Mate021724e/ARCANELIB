import pytest
from datetime import datetime, timedelta
from src.services.loan_service import LoanService
from src.services.fine_strategies import StandardFineStrategy, ProgressiveFineStrategy
from src.services.observer import LibraryEventBus, LibraryEvent, NotificationObserver
from src.storage.in_memory import (
    InMemoryBookRepository, InMemoryUserRepository, InMemoryLoanRepository
)
from src.services.book_service import BookService
from src.services.user_service import UserService
from src.models.book import Genre
from src.utils.exceptions import (
    BookNotFoundError, UserNotFoundError, LoanNotFoundError,
    BookNotAvailableError, UserBlockedError, LoanLimitExceededError,
    CannotExtendLoanError
)


@pytest.fixture
def setup():
    book_repo = InMemoryBookRepository()
    user_repo = InMemoryUserRepository()
    loan_repo = InMemoryLoanRepository()
    bus = LibraryEventBus()
    strategy = StandardFineStrategy()
    book_svc = BookService(book_repo)
    user_svc = UserService(user_repo)
    loan_svc = LoanService(loan_repo, book_repo, user_repo, strategy, bus)
    book = book_svc.add_book('Arcane Codex', 'Merlin', 'ISBN-LC-001', Genre.MANUSCRIPT, 1200, 3)
    user = user_svc.register_reader('Aldric', 'aldric@test.com')
    return {'book': book, 'user': user, 'loan_svc': loan_svc,
            'book_svc': book_svc, 'user_svc': user_svc, 'bus': bus,
            'book_repo': book_repo, 'user_repo': user_repo}


class TestBorrowBook:
    def test_borrow_success(self, setup):
        s = setup
        loan = s['loan_svc'].borrow_book(s['user'].id, s['book'].id)
        assert loan.user_id == s['user'].id
        assert loan.book_id == s['book'].id

    def test_borrow_decrements_book_copies(self, setup):
        s = setup
        s['loan_svc'].borrow_book(s['user'].id, s['book'].id)
        book = s['book_repo'].get_by_id(s['book'].id)
        assert book.available_copies == 2

    def test_borrow_adds_to_user_loans(self, setup):
        s = setup
        loan = s['loan_svc'].borrow_book(s['user'].id, s['book'].id)
        user = s['user_repo'].get_by_id(s['user'].id)
        assert loan.id in user.active_loans

    def test_borrow_missing_user_raises(self, setup):
        s = setup
        with pytest.raises(UserNotFoundError):
            s['loan_svc'].borrow_book('GHOST', s['book'].id)

    def test_borrow_missing_book_raises(self, setup):
        s = setup
        with pytest.raises(BookNotFoundError):
            s['loan_svc'].borrow_book(s['user'].id, 'GHOST_BOOK')

    def test_borrow_blocked_user_raises(self, setup):
        s = setup
        s['user'].block('test reason')
        s['user_repo'].update(s['user'])
        with pytest.raises(UserBlockedError):
            s['loan_svc'].borrow_book(s['user'].id, s['book'].id)

    def test_borrow_unavailable_book_raises(self, setup):
        s = setup
        book = s['book_svc'].add_book('Rare Tome', 'Author', 'ISBN-LC-002', Genre.CODEX, 1300, 1)
        s['loan_svc'].borrow_book(s['user'].id, book.id)
        user2 = s['user_svc'].register_reader('Bob', 'bob@test.com')
        with pytest.raises(BookNotAvailableError):
            s['loan_svc'].borrow_book(user2.id, book.id)

    def test_borrow_publishes_event(self, setup):
        s = setup
        obs = NotificationObserver()
        s['bus'].subscribe(LibraryEvent.BOOK_BORROWED, obs)
        s['loan_svc'].borrow_book(s['user'].id, s['book'].id)
        assert len(obs.get_notifications()) == 1


class TestReturnBook:
    def test_return_success(self, setup):
        s = setup
        loan = s['loan_svc'].borrow_book(s['user'].id, s['book'].id)
        returned = s['loan_svc'].return_book(loan.id)
        from src.models.loan import LoanStatus
        assert returned.status == LoanStatus.RETURNED

    def test_return_restores_book_copy(self, setup):
        s = setup
        loan = s['loan_svc'].borrow_book(s['user'].id, s['book'].id)
        s['loan_svc'].return_book(loan.id)
        book = s['book_repo'].get_by_id(s['book'].id)
        assert book.available_copies == 3

    def test_return_overdue_applies_fine(self, setup):
        s = setup
        loan = s['loan_svc'].borrow_book(s['user'].id, s['book'].id)
        loan.due_date = datetime.now() - timedelta(days=5)
        from src.storage.in_memory import InMemoryLoanRepository
        # Update via repo
        s['loan_svc']._loans.update(loan)
        returned = s['loan_svc'].return_book(loan.id)
        assert returned.fine_amount == 2.50

    def test_return_missing_loan_raises(self, setup):
        s = setup
        with pytest.raises(LoanNotFoundError):
            s['loan_svc'].return_book('GHOST_LOAN')

    def test_return_publishes_event(self, setup):
        s = setup
        obs = NotificationObserver()
        s['bus'].subscribe(LibraryEvent.BOOK_RETURNED, obs)
        loan = s['loan_svc'].borrow_book(s['user'].id, s['book'].id)
        s['loan_svc'].return_book(loan.id)
        assert len(obs.get_notifications()) == 1

    def test_return_removes_from_user_loans(self, setup):
        s = setup
        loan = s['loan_svc'].borrow_book(s['user'].id, s['book'].id)
        s['loan_svc'].return_book(loan.id)
        user = s['user_repo'].get_by_id(s['user'].id)
        assert loan.id not in user.active_loans


class TestExtendLoan:
    def test_extend_success(self, setup):
        s = setup
        loan = s['loan_svc'].borrow_book(s['user'].id, s['book'].id)
        original_due = loan.due_date
        extended = s['loan_svc'].extend_loan(loan.id, 7)
        assert extended.due_date > original_due

    def test_extend_twice_ok(self, setup):
        s = setup
        loan = s['loan_svc'].borrow_book(s['user'].id, s['book'].id)
        s['loan_svc'].extend_loan(loan.id)
        extended2 = s['loan_svc'].extend_loan(loan.id)
        assert extended2.extended_count == 2

    def test_extend_third_time_raises(self, setup):
        s = setup
        loan = s['loan_svc'].borrow_book(s['user'].id, s['book'].id)
        s['loan_svc'].extend_loan(loan.id)
        s['loan_svc'].extend_loan(loan.id)
        with pytest.raises(CannotExtendLoanError):
            s['loan_svc'].extend_loan(loan.id)

    def test_extend_missing_loan_raises(self, setup):
        s = setup
        with pytest.raises(LoanNotFoundError):
            s['loan_svc'].extend_loan('GHOST')


class TestOverdueFines:
    def test_process_overdue_fines(self, setup):
        s = setup
        loan = s['loan_svc'].borrow_book(s['user'].id, s['book'].id)
        loan.due_date = datetime.now() - timedelta(days=3)
        s['loan_svc']._loans.update(loan)
        count = s['loan_svc'].process_overdue_fines()
        assert count >= 1

    def test_calculate_fine_for_loan(self, setup):
        s = setup
        loan = s['loan_svc'].borrow_book(s['user'].id, s['book'].id)
        loan.due_date = datetime.now() - timedelta(days=4)
        s['loan_svc']._loans.update(loan)
        fine = s['loan_svc'].calculate_fine(loan.id)
        assert fine == 2.0

    def test_set_fine_strategy(self, setup):
        s = setup
        s['loan_svc'].set_fine_strategy(ProgressiveFineStrategy())
        loan = s['loan_svc'].borrow_book(s['user'].id, s['book'].id)
        loan.due_date = datetime.now() - timedelta(days=10)
        s['loan_svc']._loans.update(loan)
        fine = s['loan_svc'].calculate_fine(loan.id)
        assert fine > 0

    def test_statistics(self, setup):
        s = setup
        s['loan_svc'].borrow_book(s['user'].id, s['book'].id)
        stats = s['loan_svc'].get_statistics()
        assert stats['active'] == 1
        assert stats['total_loans'] == 1


class TestLoanServiceEdgeCases:
    def test_borrow_raises_unpaid_fines_error(self, setup):
        from src.utils.exceptions import UnpaidFinesError
        s = setup
        user = s['user_svc'].register_reader('Debtor', 'debtor@test.com')
        user.unpaid_fines = 51.0
        s['user_repo'].update(user)
        with pytest.raises(UnpaidFinesError):
            s['loan_svc'].borrow_book(user.id, s['book'].id)

    def test_borrow_raises_loan_limit_exceeded(self, setup):
        from src.utils.exceptions import LoanLimitExceededError
        from src.models.book import Genre
        s = setup
        user = s['user_svc'].register_reader('Heavy', 'heavy@test.com')
        for i in range(5):
            b = s['book_svc'].add_book(f'Book{i}', 'A', f'ISBN-LL-{i}', Genre.FICTION, 2020, 2)
            s['loan_svc'].borrow_book(user.id, b.id)
        extra = s['book_svc'].add_book('Extra', 'A', 'ISBN-LL-X', Genre.FICTION, 2020, 1)
        with pytest.raises(LoanLimitExceededError):
            s['loan_svc'].borrow_book(user.id, extra.id)

    def test_return_book_blocks_user_on_high_fine(self, setup):
        from datetime import timedelta
        from src.models.loan import Loan
        s = setup
        user = s['user_svc'].register_reader('FineUser', 'fine@test.com')
        loan = s['loan_svc'].borrow_book(user.id, s['book'].id)
        loan.borrowed_at = loan.borrowed_at - timedelta(days=120)
        loan.due_date = loan.due_date - timedelta(days=120)
        s['loan_svc']._loans.update(loan)
        returned = s['loan_svc'].return_book(loan.id)
        updated_user = s['user_repo'].get_by_id(user.id)
        assert updated_user.unpaid_fines > 0

    def test_get_loan_raises_when_not_found(self, setup):
        from src.utils.exceptions import LoanNotFoundError
        with pytest.raises(LoanNotFoundError):
            setup['loan_svc'].get_loan('no-such-loan')

    def test_get_active_loans_returns_list(self, setup):
        s = setup
        s['loan_svc'].borrow_book(s['user'].id, s['book'].id)
        assert len(s['loan_svc'].get_active_loans()) >= 1

    def test_get_overdue_loans_returns_empty_initially(self, setup):
        assert setup['loan_svc'].get_overdue_loans() == []

    def test_get_user_loans(self, setup):
        s = setup
        s['loan_svc'].borrow_book(s['user'].id, s['book'].id)
        loans = s['loan_svc'].get_user_loans(s['user'].id)
        assert len(loans) == 1
