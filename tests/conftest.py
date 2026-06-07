import pytest
from src.storage.in_memory import (
    InMemoryBookRepository, InMemoryUserRepository,
    InMemoryLoanRepository, InMemoryReservationRepository,
)
from src.services.book_service import BookService
from src.services.user_service import UserService
from src.services.loan_service import LoanService
from src.services.reservation_service import ReservationService
from src.services.fine_strategies import StandardFineStrategy
from src.services.observer import LibraryEventBus
from src.models.book import Genre


@pytest.fixture
def book_repo():
    return InMemoryBookRepository()

@pytest.fixture
def user_repo():
    return InMemoryUserRepository()

@pytest.fixture
def loan_repo():
    return InMemoryLoanRepository()

@pytest.fixture
def reservation_repo():
    return InMemoryReservationRepository()

@pytest.fixture
def event_bus():
    return LibraryEventBus()

@pytest.fixture
def book_service(book_repo):
    return BookService(book_repo)

@pytest.fixture
def user_service(user_repo):
    return UserService(user_repo)

@pytest.fixture
def fine_strategy():
    return StandardFineStrategy()

@pytest.fixture
def loan_service(loan_repo, book_repo, user_repo, fine_strategy, event_bus):
    return LoanService(loan_repo, book_repo, user_repo, fine_strategy, event_bus)

@pytest.fixture
def reservation_service(reservation_repo, book_repo, user_repo, event_bus):
    return ReservationService(reservation_repo, book_repo, user_repo, event_bus)

@pytest.fixture
def sample_book(book_service):
    return book_service.add_book("The Arcane Codex", "Merlin Sage", "978-0-000-00001-0",
                                  Genre.MANUSCRIPT, 1200, total_copies=3)

@pytest.fixture
def sample_user(user_service):
    return user_service.register_reader("Aldric Grimstone", "aldric@arcanelib.io")

@pytest.fixture
def librarian(user_service):
    return user_service.register_librarian("Helena Scrollkeeper", "helena@arcanelib.io")
