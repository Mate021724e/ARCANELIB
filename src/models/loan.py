from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Optional


class LoanStatus(Enum):
    ACTIVE = "active"
    RETURNED = "returned"
    OVERDUE = "overdue"
    LOST = "lost"


@dataclass
class Loan:
    id: str
    user_id: str
    book_id: str
    borrowed_at: datetime = field(default_factory=datetime.now)
    due_date: datetime = field(default=None)
    returned_at: Optional[datetime] = None
    status: LoanStatus = LoanStatus.ACTIVE
    fine_amount: float = 0.0
    fine_paid: bool = False
    extended_count: int = 0

    DEFAULT_LOAN_DAYS = 14
    MAX_EXTENSIONS = 2

    def __post_init__(self):
        if self.due_date is None:
            self.due_date = self.borrowed_at + timedelta(days=self.DEFAULT_LOAN_DAYS)

    def is_overdue(self, now: Optional[datetime] = None) -> bool:
        check = now or datetime.now()
        return self.status == LoanStatus.ACTIVE and check > self.due_date

    def days_overdue(self, now: Optional[datetime] = None) -> int:
        check = now or datetime.now()
        if not self.is_overdue(check):
            return 0
        return (check - self.due_date).days

    def days_until_due(self, now: Optional[datetime] = None) -> int:
        check = now or datetime.now()
        return max(0, (self.due_date - check).days)

    def can_extend(self) -> bool:
        return self.extended_count < self.MAX_EXTENSIONS and self.status == LoanStatus.ACTIVE

    def extend(self, days: int = 7) -> bool:
        if self.can_extend():
            self.due_date += timedelta(days=days)
            self.extended_count += 1
            return True
        return False

    def mark_returned(self, returned_at: Optional[datetime] = None) -> None:
        self.returned_at = returned_at or datetime.now()
        self.status = LoanStatus.RETURNED

    def mark_overdue(self) -> None:
        self.status = LoanStatus.OVERDUE

    def mark_lost(self) -> None:
        self.status = LoanStatus.LOST

    def apply_fine(self, amount: float) -> None:
        self.fine_amount += amount

    def __eq__(self, other):
        return isinstance(other, Loan) and self.id == other.id

    def __hash__(self):
        return hash(self.id)

    def __repr__(self):
        return f"Loan(id={self.id!r}, user_id={self.user_id!r}, book_id={self.book_id!r}, status={self.status})"
