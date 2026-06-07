from typing import Dict, List, Optional
from src.storage.interfaces import (
    IBookRepository, IUserRepository, ILoanRepository, IReservationRepository,
)
from src.models.user import UserStatus
from src.models.loan import LoanStatus
from src.models.reservation import ReservationStatus


class InMemoryBookRepository(IBookRepository):
    def __init__(self):
        self._store: Dict[str, object] = {}

    def add(self, book):
        self._store[book.id] = book
        return book

    def get_by_id(self, book_id: str):
        return self._store.get(book_id)

    def get_all(self) -> List:
        return list(self._store.values())

    def update(self, book):
        self._store[book.id] = book
        return book

    def delete(self, book_id: str) -> bool:
        if book_id in self._store:
            del self._store[book_id]
            return True
        return False

    def find_by_isbn(self, isbn: str):
        for book in self._store.values():
            if book.isbn == isbn:
                return book
        return None

    def find_by_author(self, author: str) -> List:
        q = author.lower()
        return [b for b in self._store.values() if q in b.author.lower()]

    def find_by_title(self, title: str) -> List:
        q = title.lower()
        return [b for b in self._store.values() if q in b.title.lower()]

    def find_available(self) -> List:
        return [b for b in self._store.values() if b.is_available()]

    def clear(self):
        self._store.clear()

    def count(self) -> int:
        return len(self._store)


class InMemoryUserRepository(IUserRepository):
    def __init__(self):
        self._store: Dict[str, object] = {}

    def add(self, user):
        self._store[user.id] = user
        return user

    def get_by_id(self, user_id: str):
        return self._store.get(user_id)

    def get_all(self) -> List:
        return list(self._store.values())

    def update(self, user):
        self._store[user.id] = user
        return user

    def delete(self, user_id: str) -> bool:
        if user_id in self._store:
            del self._store[user_id]
            return True
        return False

    def find_by_email(self, email: str):
        for user in self._store.values():
            if user.email == email:
                return user
        return None

    def find_active(self) -> List:
        return [u for u in self._store.values() if u.status == UserStatus.ACTIVE]

    def find_blocked(self) -> List:
        return [u for u in self._store.values() if u.status == UserStatus.BLOCKED]

    def clear(self):
        self._store.clear()

    def count(self) -> int:
        return len(self._store)


class InMemoryLoanRepository(ILoanRepository):
    def __init__(self):
        self._store: Dict[str, object] = {}

    def add(self, loan):
        self._store[loan.id] = loan
        return loan

    def get_by_id(self, loan_id: str):
        return self._store.get(loan_id)

    def get_all(self) -> List:
        return list(self._store.values())

    def update(self, loan):
        self._store[loan.id] = loan
        return loan

    def find_by_user(self, user_id: str) -> List:
        return [l for l in self._store.values() if l.user_id == user_id]

    def find_by_book(self, book_id: str) -> List:
        return [l for l in self._store.values() if l.book_id == book_id]

    def find_active(self) -> List:
        return [l for l in self._store.values() if l.status == LoanStatus.ACTIVE]

    def find_overdue(self) -> List:
        return [l for l in self._store.values() if l.is_overdue()]

    def find_returned(self) -> List:
        return [l for l in self._store.values() if l.status == LoanStatus.RETURNED]

    def clear(self):
        self._store.clear()

    def count(self) -> int:
        return len(self._store)


class InMemoryReservationRepository(IReservationRepository):
    def __init__(self):
        self._store: Dict[str, object] = {}

    def add(self, reservation):
        self._store[reservation.id] = reservation
        return reservation

    def get_by_id(self, res_id: str):
        return self._store.get(res_id)

    def get_all(self) -> List:
        return list(self._store.values())

    def update(self, reservation):
        self._store[reservation.id] = reservation
        return reservation

    def delete(self, res_id: str) -> bool:
        if res_id in self._store:
            del self._store[res_id]
            return True
        return False

    def find_by_user(self, user_id: str) -> List:
        return [r for r in self._store.values() if r.user_id == user_id]

    def find_by_book(self, book_id: str) -> List:
        return [r for r in self._store.values() if r.book_id == book_id]

    def find_active(self) -> List:
        return [r for r in self._store.values() if r.is_active()]

    def get_queue_for_book(self, book_id: str) -> List:
        active = [r for r in self._store.values() if r.book_id == book_id and r.is_active()]
        return sorted(active)

    def clear(self):
        self._store.clear()

    def count(self) -> int:
        return len(self._store)
