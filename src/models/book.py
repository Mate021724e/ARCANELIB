from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class BookStatus(Enum):
    AVAILABLE = "available"
    BORROWED = "borrowed"
    RESERVED = "reserved"
    LOST = "lost"
    DAMAGED = "damaged"


class Genre(Enum):
    FICTION = "fiction"
    NON_FICTION = "non_fiction"
    SCIENCE = "science"
    HISTORY = "history"
    PHILOSOPHY = "philosophy"
    POETRY = "poetry"
    MANUSCRIPT = "manuscript"
    CODEX = "codex"


@dataclass
class Book:
    id: str
    title: str
    author: str
    isbn: str
    genre: Genre
    year: int
    total_copies: int
    available_copies: int
    status: BookStatus = BookStatus.AVAILABLE
    created_at: datetime = field(default_factory=datetime.now)

    def is_available(self) -> bool:
        return self.available_copies > 0 and self.status != BookStatus.LOST

    def borrow_copy(self) -> bool:
        if self.available_copies > 0:
            self.available_copies -= 1
            if self.available_copies == 0:
                self.status = BookStatus.BORROWED
            return True
        return False

    def return_copy(self) -> None:
        if self.available_copies < self.total_copies:
            self.available_copies += 1
            if self.available_copies > 0:
                self.status = BookStatus.AVAILABLE

    def reserve_copy(self) -> bool:
        if self.available_copies > 0:
            self.available_copies -= 1
            self.status = BookStatus.RESERVED
            return True
        return False

    def mark_lost(self) -> None:
        self.status = BookStatus.LOST
        self.available_copies = max(0, self.available_copies - 1)
        self.total_copies = max(0, self.total_copies - 1)

    def mark_damaged(self) -> None:
        self.status = BookStatus.DAMAGED

    def __eq__(self, other):
        return isinstance(other, Book) and self.id == other.id

    def __hash__(self):
        return hash(self.id)

    def __repr__(self):
        return f"Book(id={self.id!r}, title={self.title!r}, author={self.author!r})"
