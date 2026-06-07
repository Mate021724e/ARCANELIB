import pytest
from src.storage.in_memory import (
    InMemoryBookRepository, InMemoryUserRepository,
    InMemoryLoanRepository, InMemoryReservationRepository,
)
from src.models.book import Book, Genre, BookStatus
from src.models.user import User, UserRole, UserStatus
from src.models.loan import Loan, LoanStatus
from src.models.reservation import Reservation, ReservationStatus
from datetime import datetime


def book(id='B1', **kw):
    d = dict(id=id, title='T', author='A', isbn=id, genre=Genre.FICTION, year=2020, total_copies=2, available_copies=2)
    d.update(kw)
    return Book(**d)

def user(id='U1', **kw):
    d = dict(id=id, name='Alice', email=f'{id}@t.com', role=UserRole.READER)
    d.update(kw)
    return User(**d)

def loan(id='L1', **kw):
    d = dict(id=id, user_id='U1', book_id='B1', borrowed_at=datetime(2024,1,1))
    d.update(kw)
    return Loan(**d)

def res(id='R1', **kw):
    d = dict(id=id, user_id='U1', book_id='B1', created_at=datetime(2024,1,1))
    d.update(kw)
    return Reservation(**d)


class TestBookRepository:
    def test_add_and_get(self):
        repo = InMemoryBookRepository()
        b = repo.add(book())
        assert repo.get_by_id('B1') == b

    def test_get_missing_returns_none(self):
        repo = InMemoryBookRepository()
        assert repo.get_by_id('X') is None

    def test_get_all(self):
        repo = InMemoryBookRepository()
        repo.add(book('B1'))
        repo.add(book('B2', isbn='B2'))
        assert len(repo.get_all()) == 2

    def test_update(self):
        repo = InMemoryBookRepository()
        b = repo.add(book())
        b.title = 'Updated'
        repo.update(b)
        assert repo.get_by_id('B1').title == 'Updated'

    def test_delete(self):
        repo = InMemoryBookRepository()
        repo.add(book())
        assert repo.delete('B1') is True
        assert repo.get_by_id('B1') is None

    def test_delete_missing(self):
        repo = InMemoryBookRepository()
        assert repo.delete('X') is False

    def test_find_by_isbn(self):
        repo = InMemoryBookRepository()
        repo.add(book(isbn='ISBN-123'))
        found = repo.find_by_isbn('ISBN-123')
        assert found is not None

    def test_find_by_author_case_insensitive(self):
        repo = InMemoryBookRepository()
        repo.add(book(author='Tolkien'))
        results = repo.find_by_author('tolkien')
        assert len(results) == 1

    def test_find_by_title_partial(self):
        repo = InMemoryBookRepository()
        repo.add(book(title='Lord of the Rings'))
        results = repo.find_by_title('lord')
        assert len(results) == 1

    def test_find_available(self):
        repo = InMemoryBookRepository()
        repo.add(book('B1', available_copies=1))
        repo.add(book('B2', isbn='B2', available_copies=0))
        avail = repo.find_available()
        assert len(avail) == 1

    def test_clear(self):
        repo = InMemoryBookRepository()
        repo.add(book())
        repo.clear()
        assert repo.count() == 0


class TestUserRepository:
    def test_add_and_get(self):
        repo = InMemoryUserRepository()
        u = repo.add(user())
        assert repo.get_by_id('U1') == u

    def test_find_by_email(self):
        repo = InMemoryUserRepository()
        repo.add(user(email='unique@test.com'))
        found = repo.find_by_email('unique@test.com')
        assert found is not None

    def test_find_active(self):
        repo = InMemoryUserRepository()
        u1 = user('U1')
        u2 = user('U2', email='u2@t.com')
        u2.block('reason')
        repo.add(u1)
        repo.add(u2)
        assert len(repo.find_active()) == 1

    def test_find_blocked(self):
        repo = InMemoryUserRepository()
        u1 = user('U1')
        u1.block('reason')
        repo.add(u1)
        repo.add(user('U2', email='u2@t.com'))
        assert len(repo.find_blocked()) == 1

    def test_delete_user(self):
        repo = InMemoryUserRepository()
        repo.add(user())
        assert repo.delete('U1') is True
        assert repo.get_by_id('U1') is None


class TestLoanRepository:
    def test_add_and_get(self):
        repo = InMemoryLoanRepository()
        l = repo.add(loan())
        assert repo.get_by_id('L1') == l

    def test_find_by_user(self):
        repo = InMemoryLoanRepository()
        repo.add(loan('L1', user_id='U1'))
        repo.add(loan('L2', user_id='U2'))
        results = repo.find_by_user('U1')
        assert len(results) == 1

    def test_find_by_book(self):
        repo = InMemoryLoanRepository()
        repo.add(loan('L1', book_id='B1'))
        repo.add(loan('L2', book_id='B2'))
        assert len(repo.find_by_book('B1')) == 1

    def test_find_active(self):
        repo = InMemoryLoanRepository()
        l1 = loan('L1')
        l2 = loan('L2')
        l2.mark_returned()
        repo.add(l1)
        repo.add(l2)
        assert len(repo.find_active()) == 1

    def test_find_overdue(self):
        from datetime import timedelta
        repo = InMemoryLoanRepository()
        l = loan()
        l.due_date = datetime(2020, 1, 1)  # far in the past
        repo.add(l)
        assert len(repo.find_overdue()) == 1


class TestReservationRepository:
    def test_add_and_get(self):
        repo = InMemoryReservationRepository()
        r = repo.add(res())
        assert repo.get_by_id('R1') == r

    def test_find_by_user(self):
        repo = InMemoryReservationRepository()
        repo.add(res('R1', user_id='U1'))
        repo.add(res('R2', user_id='U2'))
        assert len(repo.find_by_user('U1')) == 1

    def test_find_active(self):
        repo = InMemoryReservationRepository()
        r1 = res('R1')
        r2 = res('R2')
        r2.cancel()
        repo.add(r1)
        repo.add(r2)
        assert len(repo.find_active()) == 1

    def test_queue_sorted_by_priority(self):
        from datetime import timedelta
        repo = InMemoryReservationRepository()
        r1 = res('R1', book_id='B1', priority=1, created_at=datetime(2024,1,1))
        r2 = res('R2', book_id='B1', priority=0, created_at=datetime(2024,1,2))
        repo.add(r1)
        repo.add(r2)
        queue = repo.get_queue_for_book('B1')
        assert queue[0].id == 'R2'

    def test_delete(self):
        repo = InMemoryReservationRepository()
        repo.add(res())
        assert repo.delete('R1') is True
        assert repo.get_by_id('R1') is None


class TestInMemoryRepoEdgeCases:
    def test_book_repo_delete_nonexistent_returns_false(self):
        from src.storage.in_memory import InMemoryBookRepository
        repo = InMemoryBookRepository()
        assert repo.delete('no-such-id') is False

    def test_book_repo_clear_and_count(self):
        from src.storage.in_memory import InMemoryBookRepository
        from src.models.book import Book, Genre, BookStatus
        repo = InMemoryBookRepository()
        b = Book(id='b-clr-1', title='T', author='A', isbn='I', genre=Genre.FICTION,
                 year=2020, total_copies=1, available_copies=1)
        repo.add(b)
        assert repo.count() == 1
        repo.clear()
        assert repo.count() == 0

    def test_user_repo_clear_and_count(self):
        from src.storage.in_memory import InMemoryUserRepository
        from src.models.user import User, UserRole
        repo = InMemoryUserRepository()
        u = User(id='u-clr-1', name='X', email='x@x.com', role=UserRole.READER)
        repo.add(u)
        assert repo.count() == 1
        repo.clear()
        assert repo.count() == 0

    def test_reservation_repo_delete_nonexistent_returns_false(self):
        from src.storage.in_memory import InMemoryReservationRepository
        repo = InMemoryReservationRepository()
        assert repo.delete('no-such-id') is False

    def test_reservation_repo_find_by_book(self):
        from src.storage.in_memory import InMemoryReservationRepository
        from src.models.reservation import Reservation
        repo = InMemoryReservationRepository()
        r = Reservation(id='r-fb-1', user_id='u1', book_id='b-target')
        repo.add(r)
        results = repo.find_by_book('b-target')
        assert len(results) == 1

    def test_reservation_repo_clear_and_count(self):
        from src.storage.in_memory import InMemoryReservationRepository
        from src.models.reservation import Reservation
        repo = InMemoryReservationRepository()
        r = Reservation(id='r-clr-1', user_id='u1', book_id='b1')
        repo.add(r)
        assert repo.count() == 1
        repo.clear()
        assert repo.count() == 0

    def test_loan_repo_clear_and_count(self):
        from src.storage.in_memory import InMemoryLoanRepository
        from src.models.loan import Loan
        repo = InMemoryLoanRepository()
        l = Loan(id='l-clr-1', user_id='u1', book_id='b1')
        repo.add(l)
        assert repo.count() == 1
        repo.clear()
        assert repo.count() == 0


class TestUserRepoDeleteFalse:
    def test_user_repo_delete_nonexistent_returns_false(self):
        from src.storage.in_memory import InMemoryUserRepository
        repo = InMemoryUserRepository()
        assert repo.delete('no-such-user') is False
