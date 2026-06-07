class ArcaneLibError(Exception):
    pass


class BookNotFoundError(ArcaneLibError):
    def __init__(self, book_id: str):
        self.book_id = book_id
        super().__init__(f"Book not found: {book_id}")


class UserNotFoundError(ArcaneLibError):
    def __init__(self, user_id: str):
        self.user_id = user_id
        super().__init__(f"User not found: {user_id}")


class LoanNotFoundError(ArcaneLibError):
    def __init__(self, loan_id: str):
        self.loan_id = loan_id
        super().__init__(f"Loan not found: {loan_id}")


class ReservationNotFoundError(ArcaneLibError):
    def __init__(self, res_id: str):
        self.res_id = res_id
        super().__init__(f"Reservation not found: {res_id}")


class BookNotAvailableError(ArcaneLibError):
    def __init__(self, book_id: str):
        super().__init__(f"Book not available: {book_id}")


class UserBlockedError(ArcaneLibError):
    def __init__(self, user_id: str, reason: str = ''):
        super().__init__(f"User is blocked: {user_id}. Reason: {reason}")


class LoanLimitExceededError(ArcaneLibError):
    def __init__(self, user_id: str):
        super().__init__(f"Loan limit exceeded for user: {user_id}")


class ReservationLimitExceededError(ArcaneLibError):
    def __init__(self, user_id: str):
        super().__init__(f"Reservation limit exceeded for user: {user_id}")


class CannotExtendLoanError(ArcaneLibError):
    def __init__(self, loan_id: str):
        super().__init__(f"Cannot extend loan: {loan_id}")


class DuplicateISBNError(ArcaneLibError):
    def __init__(self, isbn: str):
        super().__init__(f"Book with ISBN already exists: {isbn}")


class DuplicateEmailError(ArcaneLibError):
    def __init__(self, email: str):
        super().__init__(f"User with email already exists: {email}")


class InsufficientPermissionsError(ArcaneLibError):
    def __init__(self, user_id: str, action: str):
        super().__init__(f"User {user_id} lacks permission for: {action}")


class UnpaidFinesError(ArcaneLibError):
    def __init__(self, user_id: str, amount: float):
        super().__init__(f"User {user_id} has unpaid fines: {amount:.2f}")
