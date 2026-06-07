from datetime import datetime
from typing import List, Optional
from src.models.loan import Loan, LoanStatus
from src.models.book import BookStatus
from src.storage.interfaces import ILoanRepository, IBookRepository, IUserRepository, IFineCalculator
from src.services.observer import LibraryEventBus, LibraryEvent
from src.utils.id_generator import generate_loan_id
from src.utils.exceptions import (
    BookNotFoundError, UserNotFoundError, LoanNotFoundError,
    BookNotAvailableError, UserBlockedError, LoanLimitExceededError,
    CannotExtendLoanError, UnpaidFinesError,
)


class LoanService:
    def __init__(
        self,
        loan_repo: ILoanRepository,
        book_repo: IBookRepository,
        user_repo: IUserRepository,
        fine_calculator: IFineCalculator,
        event_bus: Optional[LibraryEventBus] = None,
    ):
        self._loans = loan_repo
        self._books = book_repo
        self._users = user_repo
        self._fine_calc = fine_calculator
        self._bus = event_bus or LibraryEventBus()

    def borrow_book(self, user_id: str, book_id: str) -> Loan:
        user = self._users.get_by_id(user_id)
        if not user:
            raise UserNotFoundError(user_id)
        book = self._books.get_by_id(book_id)
        if not book:
            raise BookNotFoundError(book_id)
        if user.is_blocked():
            raise UserBlockedError(user_id, user.block_reason or '')
        if not user.can_borrow():
            if user.unpaid_fines > user.MAX_UNPAID_FINES:
                raise UnpaidFinesError(user_id, user.unpaid_fines)
            raise LoanLimitExceededError(user_id)
        if not book.is_available():
            raise BookNotAvailableError(book_id)

        book.borrow_copy()
        self._books.update(book)

        loan = Loan(id=generate_loan_id(), user_id=user_id, book_id=book_id)
        self._loans.add(loan)

        user.add_loan(loan.id)
        self._users.update(user)

        self._bus.publish(LibraryEvent.BOOK_BORROWED, {
            'user_id': user_id, 'book_id': book_id, 'loan_id': loan.id,
        })
        return loan

    def return_book(self, loan_id: str, returned_at: Optional[datetime] = None) -> Loan:
        loan = self._loans.get_by_id(loan_id)
        if not loan:
            raise LoanNotFoundError(loan_id)

        now = returned_at or datetime.now()
        fine = self._fine_calc.calculate(loan) if loan.is_overdue(now) else 0.0

        loan.mark_returned(now)
        if fine > 0:
            loan.apply_fine(fine)
        self._loans.update(loan)

        book = self._books.get_by_id(loan.book_id)
        if book:
            book.return_copy()
            self._books.update(book)

        user = self._users.get_by_id(loan.user_id)
        if user:
            user.remove_loan(loan_id)
            if fine > 0:
                user.add_fine(fine)
                if user.unpaid_fines > user.MAX_UNPAID_FINES:
                    user.block('Unpaid fines exceeded limit')
            self._users.update(user)

        self._bus.publish(LibraryEvent.BOOK_RETURNED, {
            'loan_id': loan_id, 'fine': fine, 'book_id': loan.book_id,
        })
        if book and book.is_available():
            self._bus.publish(LibraryEvent.BOOK_AVAILABLE, {'book_id': book.id})
        return loan

    def extend_loan(self, loan_id: str, days: int = 7) -> Loan:
        loan = self._loans.get_by_id(loan_id)
        if not loan:
            raise LoanNotFoundError(loan_id)
        if not loan.can_extend():
            raise CannotExtendLoanError(loan_id)
        loan.extend(days)
        self._loans.update(loan)
        self._bus.publish(LibraryEvent.LOAN_EXTENDED, {'loan_id': loan_id, 'days': days})
        return loan

    def get_loan(self, loan_id: str) -> Loan:
        loan = self._loans.get_by_id(loan_id)
        if not loan:
            raise LoanNotFoundError(loan_id)
        return loan

    def get_active_loans(self) -> List[Loan]:
        return self._loans.find_active()

    def get_overdue_loans(self) -> List[Loan]:
        return self._loans.find_overdue()

    def get_user_loans(self, user_id: str) -> List[Loan]:
        return self._loans.find_by_user(user_id)

    def process_overdue_fines(self) -> int:
        processed = 0
        for loan in self._loans.find_overdue():
            user = self._users.get_by_id(loan.user_id)
            if user:
                loan.mark_overdue()
                self._loans.update(loan)
                fine = self._fine_calc.calculate(loan)
                self._bus.publish(LibraryEvent.LOAN_OVERDUE, {
                    'loan_id': loan.id, 'user_id': user.id, 'fine': fine,
                })
                processed += 1
        return processed

    def calculate_fine(self, loan_id: str) -> float:
        return self._fine_calc.calculate(self.get_loan(loan_id))

    def set_fine_strategy(self, strategy: IFineCalculator) -> None:
        self._fine_calc = strategy

    def get_statistics(self) -> dict:
        all_loans = self._loans.get_all()
        return {
            'total_loans': len(all_loans),
            'active': len(self._loans.find_active()),
            'overdue': len(self._loans.find_overdue()),
            'returned': len(self._loans.find_returned()),
            'total_fines': sum(l.fine_amount for l in all_loans),
        }
