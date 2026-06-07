from typing import List, Optional
from src.models.book import Book, BookStatus, Genre
from src.storage.interfaces import IBookRepository
from src.utils.id_generator import generate_book_id
from src.utils.exceptions import BookNotFoundError, DuplicateISBNError


class BookService:
    def __init__(self, book_repo: IBookRepository):
        self._repo = book_repo

    def add_book(self, title: str, author: str, isbn: str, genre: Genre,
                 year: int, total_copies: int = 1) -> Book:
        if self._repo.find_by_isbn(isbn):
            raise DuplicateISBNError(isbn)
        book = Book(
            id=generate_book_id(),
            title=title,
            author=author,
            isbn=isbn,
            genre=genre,
            year=year,
            total_copies=total_copies,
            available_copies=total_copies,
        )
        return self._repo.add(book)

    def get_book(self, book_id: str) -> Book:
        book = self._repo.get_by_id(book_id)
        if not book:
            raise BookNotFoundError(book_id)
        return book

    def get_all_books(self) -> List[Book]:
        return self._repo.get_all()

    def find_by_title(self, title: str) -> List[Book]:
        return self._repo.find_by_title(title)

    def find_by_author(self, author: str) -> List[Book]:
        return self._repo.find_by_author(author)

    def find_available(self) -> List[Book]:
        return self._repo.find_available()

    def find_by_isbn(self, isbn: str) -> Optional[Book]:
        return self._repo.find_by_isbn(isbn)

    def update_book(self, book_id: str, **kwargs) -> Book:
        book = self.get_book(book_id)
        for key, value in kwargs.items():
            if hasattr(book, key):
                setattr(book, key, value)
        return self._repo.update(book)

    def delete_book(self, book_id: str) -> bool:
        self.get_book(book_id)
        return self._repo.delete(book_id)

    def add_copies(self, book_id: str, count: int) -> Book:
        book = self.get_book(book_id)
        book.total_copies += count
        book.available_copies += count
        if book.available_copies > 0:
            book.status = BookStatus.AVAILABLE
        return self._repo.update(book)

    def mark_lost(self, book_id: str) -> Book:
        book = self.get_book(book_id)
        book.mark_lost()
        return self._repo.update(book)

    def mark_damaged(self, book_id: str) -> Book:
        book = self.get_book(book_id)
        book.mark_damaged()
        return self._repo.update(book)

    def get_books_by_genre(self, genre: Genre) -> List[Book]:
        return [b for b in self._repo.get_all() if b.genre == genre]

    def get_statistics(self) -> dict:
        all_books = self._repo.get_all()
        return {
            'total_books': len(all_books),
            'available': sum(1 for b in all_books if b.is_available()),
            'borrowed': sum(1 for b in all_books if b.status == BookStatus.BORROWED),
            'total_copies': sum(b.total_copies for b in all_books),
            'available_copies': sum(b.available_copies for b in all_books),
        }
