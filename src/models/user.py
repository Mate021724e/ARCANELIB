from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import List, Optional


class UserRole(Enum):
    READER = "reader"
    LIBRARIAN = "librarian"
    ADMIN = "admin"


class UserStatus(Enum):
    ACTIVE = "active"
    BLOCKED = "blocked"
    SUSPENDED = "suspended"


@dataclass
class User:
    id: str
    name: str
    email: str
    role: UserRole
    status: UserStatus = UserStatus.ACTIVE
    active_loans: List[str] = field(default_factory=list)
    active_reservations: List[str] = field(default_factory=list)
    total_fines: float = 0.0
    unpaid_fines: float = 0.0
    created_at: datetime = field(default_factory=datetime.now)
    blocked_at: Optional[datetime] = None
    block_reason: Optional[str] = None

    MAX_LOANS = 5
    MAX_RESERVATIONS = 3
    MAX_UNPAID_FINES = 50.0

    def is_active(self) -> bool:
        return self.status == UserStatus.ACTIVE

    def is_blocked(self) -> bool:
        return self.status == UserStatus.BLOCKED

    def can_borrow(self) -> bool:
        return (
            self.is_active()
            and len(self.active_loans) < self.MAX_LOANS
            and self.unpaid_fines <= self.MAX_UNPAID_FINES
        )

    def can_reserve(self) -> bool:
        return (
            self.is_active()
            and len(self.active_reservations) < self.MAX_RESERVATIONS
            and self.unpaid_fines <= self.MAX_UNPAID_FINES
        )

    def block(self, reason: str) -> None:
        self.status = UserStatus.BLOCKED
        self.blocked_at = datetime.now()
        self.block_reason = reason

    def unblock(self) -> None:
        self.status = UserStatus.ACTIVE
        self.blocked_at = None
        self.block_reason = None

    def suspend(self) -> None:
        self.status = UserStatus.SUSPENDED

    def add_loan(self, loan_id: str) -> None:
        if loan_id not in self.active_loans:
            self.active_loans.append(loan_id)

    def remove_loan(self, loan_id: str) -> None:
        if loan_id in self.active_loans:
            self.active_loans.remove(loan_id)

    def add_reservation(self, reservation_id: str) -> None:
        if reservation_id not in self.active_reservations:
            self.active_reservations.append(reservation_id)

    def remove_reservation(self, reservation_id: str) -> None:
        if reservation_id in self.active_reservations:
            self.active_reservations.remove(reservation_id)

    def add_fine(self, amount: float) -> None:
        if amount > 0:
            self.total_fines += amount
            self.unpaid_fines += amount

    def pay_fine(self, amount: float) -> float:
        paid = min(amount, self.unpaid_fines)
        self.unpaid_fines -= paid
        return paid

    def pay_all_fines(self) -> float:
        paid = self.unpaid_fines
        self.unpaid_fines = 0.0
        return paid

    def __eq__(self, other):
        return isinstance(other, User) and self.id == other.id

    def __hash__(self):
        return hash(self.id)

    def __repr__(self):
        return f"User(id={self.id!r}, name={self.name!r}, role={self.role})"
