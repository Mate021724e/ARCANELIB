import pytest
from src.models.book import Book, BookStatus, Genre
from datetime import datetime


def make_book(**kwargs):
    defaults = dict(
        id='B1', title='Test', author='Auth', isbn='000', genre=Genre.FICTION,
        year=2020, total_copies=2, available_copies=2
    )
    defaults.update(kwargs)
    return Book(**defaults)


class TestBookCreation:
    def test_book_defaults(self):
        b = make_book()
        assert b.status == BookStatus.AVAILABLE
        assert isinstance(b.created_at, datetime)

    def test_book_is_available_when_copies_exist(self):
        b = make_book(available_copies=1)
        assert b.is_available() is True

    def test_book_not_available_when_zero_copies(self):
        b = make_book(available_copies=0)
        assert b.is_available() is False

    def test_book_not_available_when_lost(self):
        b = make_book(status=BookStatus.LOST)
        assert b.is_available() is False

    def test_book_repr(self):
        b = make_book(id='B1', title='MyBook', author='Auth')
        r = repr(b)
        assert 'B1' in r
        assert 'MyBook' in r


class TestBookBorrow:
    def test_borrow_decrements_copies(self):
        b = make_book(available_copies=2)
        b.borrow_copy()
        assert b.available_copies == 1

    def test_borrow_last_copy_changes_status(self):
        b = make_book(available_copies=1)
        b.borrow_copy()
        assert b.status == BookStatus.BORROWED
        assert b.available_copies == 0

    def test_borrow_when_none_available_returns_false(self):
        b = make_book(available_copies=0)
        result = b.borrow_copy()
        assert result is False

    def test_borrow_returns_true_on_success(self):
        b = make_book(available_copies=1)
        assert b.borrow_copy() is True


class TestBookReturn:
    def test_return_increments_copies(self):
        b = make_book(available_copies=0, status=BookStatus.BORROWED)
        b.return_copy()
        assert b.available_copies == 1

    def test_return_restores_available_status(self):
        b = make_book(available_copies=0, status=BookStatus.BORROWED)
        b.return_copy()
        assert b.status == BookStatus.AVAILABLE

    def test_return_does_not_exceed_total(self):
        b = make_book(total_copies=2, available_copies=2)
        b.return_copy()
        assert b.available_copies == 2


class TestBookReserve:
    def test_reserve_decrements_copies(self):
        b = make_book(available_copies=2)
        b.reserve_copy()
        assert b.available_copies == 1

    def test_reserve_sets_reserved_status(self):
        b = make_book(available_copies=1)
        b.reserve_copy()
        assert b.status == BookStatus.RESERVED

    def test_reserve_fails_when_no_copies(self):
        b = make_book(available_copies=0)
        assert b.reserve_copy() is False


class TestBookLostDamaged:
    def test_mark_lost(self):
        b = make_book(total_copies=2, available_copies=1)
        b.mark_lost()
        assert b.status == BookStatus.LOST

    def test_mark_damaged(self):
        b = make_book()
        b.mark_damaged()
        assert b.status == BookStatus.DAMAGED

    def test_lost_not_available(self):
        b = make_book()
        b.mark_lost()
        assert not b.is_available()


class TestBookEquality:
    def test_equal_by_id(self):
        b1 = make_book(id='X')
        b2 = make_book(id='X')
        assert b1 == b2

    def test_not_equal_different_id(self):
        b1 = make_book(id='X')
        b2 = make_book(id='Y')
        assert b1 != b2

    def test_not_equal_to_non_book(self):
        b = make_book(id='X')
        assert b != 'not a book'

    def test_hashable(self):
        b = make_book(id='X')
        s = {b}
        assert b in s
