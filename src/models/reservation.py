from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Optional


class ReservationStatus(Enum):
    PENDING = "pending"
    READY = "ready"
    FULFILLED = "fulfilled"
    CANCELLED = "cancelled"
    EXPIRED = "expired"


@dataclass
class Reservation:
    id: str
    user_id: str
    book_id: str
    created_at: datetime = field(default_factory=datetime.now)
    expires_at: datetime = field(default=None)
    status: ReservationStatus = ReservationStatus.PENDING
    priority: int = 0
    notified: bool = False
    fulfilled_at: Optional[datetime] = None

    RESERVATION_HOLD_DAYS = 3

    def __post_init__(self):
        if self.expires_at is None:
            self.expires_at = self.created_at + timedelta(days=30)

    def is_expired(self, now: Optional[datetime] = None) -> bool:
        check = now or datetime.now()
        return (
            check > self.expires_at
            and self.status not in (ReservationStatus.FULFILLED, ReservationStatus.CANCELLED)
        )

    def is_active(self) -> bool:
        return self.status in (ReservationStatus.PENDING, ReservationStatus.READY)

    def mark_ready(self) -> None:
        if self.status == ReservationStatus.PENDING:
            self.status = ReservationStatus.READY
            self.expires_at = datetime.now() + timedelta(days=self.RESERVATION_HOLD_DAYS)

    def fulfill(self) -> bool:
        if self.status == ReservationStatus.READY:
            self.status = ReservationStatus.FULFILLED
            self.fulfilled_at = datetime.now()
            return True
        return False

    def cancel(self) -> bool:
        if self.status in (ReservationStatus.PENDING, ReservationStatus.READY):
            self.status = ReservationStatus.CANCELLED
            return True
        return False

    def expire(self) -> None:
        self.status = ReservationStatus.EXPIRED

    def __eq__(self, other):
        return isinstance(other, Reservation) and self.id == other.id

    def __hash__(self):
        return hash(self.id)

    def __lt__(self, other):
        if self.priority != other.priority:
            return self.priority < other.priority
        return self.created_at < other.created_at
