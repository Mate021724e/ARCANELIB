import pytest
from src.services.book_service import BookService
from src.storage.in_memory import InMemoryBookRepository
from src.models.book import Genre, BookStatus
from src.utils.exceptions import BookNotFoundError, DuplicateISBNError


@pytest.fixture
def service():
    return BookService(InMemoryBookRepository())


class TestAddBook:
    def test_add_book_success(self, service):
        b = service.add_book('Test', 'Author', 'ISBN-001', Genre.FICTION, 2020)
        assert b.id is not None
        assert b.title == 'Test'

    def test_add_book_duplicate_isbn_raises(self, service):
        service.add_book('Book1', 'Author', 'ISBN-DUP', Genre.FICTION, 2020)
        with pytest.raises(DuplicateISBNError):
            service.add_book('Book2', 'Other', 'ISBN-DUP', Genre.FICTION, 2020)

    def test_add_book_sets_available_copies(self, service):
        b = service.add_book('T', 'A', 'ISBN-002', Genre.FICTION, 2020, total_copies=5)
        assert b.available_copies == 5

    def test_add_book_default_one_copy(self, service):
        b = service.add_book('T', 'A', 'ISBN-003', Genre.FICTION, 2020)
        assert b.total_copies == 1


class TestGetBook:
    def test_get_existing(self, service):
        b = service.add_book('T', 'A', 'ISBN-004', Genre.FICTION, 2020)
        assert service.get_book(b.id).id == b.id

    def test_get_missing_raises(self, service):
        with pytest.raises(BookNotFoundError):
            service.get_book('MISSING')


class TestSearchBooks:
    def test_find_by_title(self, service):
        service.add_book('Lord of the Rings', 'Tolkien', 'ISBN-005', Genre.FICTION, 1954)
        results = service.find_by_title('lord')
        assert len(results) == 1

    def test_find_by_author(self, service):
        service.add_book('LOTR', 'Tolkien', 'ISBN-006', Genre.FICTION, 1954)
        results = service.find_by_author('tolkien')
        assert len(results) == 1

    def test_find_available(self, service):
        service.add_book('A', 'X', 'ISBN-007', Genre.FICTION, 2020)
        results = service.find_available()
        assert len(results) == 1

    def test_find_by_genre(self, service):
        service.add_book('Science Book', 'Author', 'ISBN-008', Genre.SCIENCE, 2020)
        service.add_book('History Book', 'Author2', 'ISBN-009', Genre.HISTORY, 2020)
        results = service.get_books_by_genre(Genre.SCIENCE)
        assert len(results) == 1


class TestBookManagement:
    def test_add_copies(self, service):
        b = service.add_book('T', 'A', 'ISBN-010', Genre.FICTION, 2020, 1)
        updated = service.add_copies(b.id, 2)
        assert updated.total_copies == 3
        assert updated.available_copies == 3

    def test_mark_lost(self, service):
        b = service.add_book('T', 'A', 'ISBN-011', Genre.FICTION, 2020)
        updated = service.mark_lost(b.id)
        assert updated.status == BookStatus.LOST

    def test_mark_damaged(self, service):
        b = service.add_book('T', 'A', 'ISBN-012', Genre.FICTION, 2020)
        updated = service.mark_damaged(b.id)
        assert updated.status == BookStatus.DAMAGED

    def test_delete_book(self, service):
        b = service.add_book('T', 'A', 'ISBN-013', Genre.FICTION, 2020)
        assert service.delete_book(b.id) is True
        with pytest.raises(BookNotFoundError):
            service.get_book(b.id)

    def test_statistics(self, service):
        service.add_book('T', 'A', 'ISBN-014', Genre.FICTION, 2020, 3)
        stats = service.get_statistics()
        assert stats['total_books'] == 1
        assert stats['total_copies'] == 3


class TestBookServiceEdgeCases:
    def test_get_all_books_empty(self, service):
        assert service.get_all_books() == []

    def test_get_all_books_returns_all(self, service):
        service.add_book('A', 'X', 'ISBN-GA-1', Genre.FICTION, 2020)
        service.add_book('B', 'Y', 'ISBN-GA-2', Genre.FICTION, 2021)
        assert len(service.get_all_books()) == 2

    def test_find_by_isbn_returns_none_when_missing(self, service):
        assert service.find_by_isbn('NONEXISTENT') is None

    def test_find_by_isbn_returns_book(self, service):
        service.add_book('T', 'A', 'ISBN-FI-1', Genre.FICTION, 2020)
        assert service.find_by_isbn('ISBN-FI-1') is not None

    def test_update_book_changes_title(self, service):
        b = service.add_book('Old', 'A', 'ISBN-UB-1', Genre.FICTION, 2020)
        updated = service.update_book(b.id, title='New')
        assert updated.title == 'New'

    def test_update_book_ignores_unknown_field(self, service):
        b = service.add_book('T', 'A', 'ISBN-UB-2', Genre.FICTION, 2020)
        updated = service.update_book(b.id, nonexistent_field='x')
        assert updated.title == 'T'

    def test_update_book_not_found_raises(self, service):
        from src.utils.exceptions import BookNotFoundError
        with pytest.raises(BookNotFoundError):
            service.update_book('no-such-id', title='X')
