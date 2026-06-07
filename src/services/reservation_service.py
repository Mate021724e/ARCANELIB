from datetime import datetime
from typing import List, Optional
from src.models.reservation import Reservation, ReservationStatus
from src.storage.interfaces import IReservationRepository, IBookRepository, IUserRepository
from src.services.observer import LibraryEventBus, LibraryEvent
from src.utils.id_generator import generate_reservation_id
from src.utils.exceptions import (
    BookNotFoundError, UserNotFoundError, ReservationNotFoundError,
    UserBlockedError, ReservationLimitExceededError,
)


class ReservationService:
    def __init__(
        self,
        res_repo: IReservationRepository,
        book_repo: IBookRepository,
        user_repo: IUserRepository,
        event_bus: Optional[LibraryEventBus] = None,
    ):
        self._reservations = res_repo
        self._books = book_repo
        self._users = user_repo
        self._bus = event_bus or LibraryEventBus()

    def reserve_book(self, user_id: str, book_id: str, priority: int = 0) -> Reservation:
        user = self._users.get_by_id(user_id)
        if not user:
            raise UserNotFoundError(user_id)
        book = self._books.get_by_id(book_id)
        if not book:
            raise BookNotFoundError(book_id)
        if user.is_blocked():
            raise UserBlockedError(user_id, user.block_reason or '')
        if not user.can_reserve():
            raise ReservationLimitExceededError(user_id)

        existing = [r for r in self._reservations.find_by_user(user_id)
                    if r.book_id == book_id and r.is_active()]
        if existing:
            return existing[0]

        reservation = Reservation(
            id=generate_reservation_id(),
            user_id=user_id,
            book_id=book_id,
            priority=priority,
        )
        if book.is_available():
            book.reserve_copy()
            self._books.update(book)
            reservation.mark_ready()

        self._reservations.add(reservation)
        user.add_reservation(reservation.id)
        self._users.update(user)

        self._bus.publish(LibraryEvent.BOOK_RESERVED, {
            'user_id': user_id, 'book_id': book_id, 'reservation_id': reservation.id,
        })
        if reservation.status == ReservationStatus.READY:
            self._bus.publish(LibraryEvent.RESERVATION_READY, {
                'reservation_id': reservation.id, 'user_id': user_id, 'book_id': book_id,
            })
        return reservation

    def cancel_reservation(self, reservation_id: str) -> Reservation:
        res = self._reservations.get_by_id(reservation_id)
        if not res:
            raise ReservationNotFoundError(reservation_id)

        was_ready = res.status == ReservationStatus.READY
        book_id = res.book_id

        if res.cancel():
            user = self._users.get_by_id(res.user_id)
            if user:
                user.remove_reservation(reservation_id)
                self._users.update(user)
            if was_ready:
                book = self._books.get_by_id(book_id)
                if book:
                    book.return_copy()
                    self._books.update(book)
            self._reservations.update(res)
            self._bus.publish(LibraryEvent.RESERVATION_CANCELLED, {
                'reservation_id': reservation_id,
            })
            self._notify_next_in_queue(book_id)
        return res

    def fulfill_reservation(self, reservation_id: str) -> Reservation:
        res = self._reservations.get_by_id(reservation_id)
        if not res:
            raise ReservationNotFoundError(reservation_id)
        if res.fulfill():
            user = self._users.get_by_id(res.user_id)
            if user:
                user.remove_reservation(reservation_id)
                self._users.update(user)
            self._reservations.update(res)
        return res

    def get_queue_for_book(self, book_id: str) -> List[Reservation]:
        return self._reservations.get_queue_for_book(book_id)

    def expire_old_reservations(self, now: Optional[datetime] = None) -> int:
        count = 0
        check_time = now or datetime.now()
        for res in self._reservations.find_active():
            if res.is_expired(check_time):
                res.expire()
                self._reservations.update(res)
                user = self._users.get_by_id(res.user_id)
                if user:
                    user.remove_reservation(res.id)
                    self._users.update(user)
                count += 1
        return count

    def _notify_next_in_queue(self, book_id: str) -> None:
        queue = self._reservations.get_queue_for_book(book_id)
        pending = [r for r in queue if r.status == ReservationStatus.PENDING]
        if not pending:
            return
        next_res = pending[0]
        book = self._books.get_by_id(book_id)
        if book and book.is_available():
            book.reserve_copy()
            self._books.update(book)
            next_res.mark_ready()
            self._reservations.update(next_res)
            self._bus.publish(LibraryEvent.RESERVATION_READY, {
                'reservation_id': next_res.id,
                'user_id': next_res.user_id,
                'book_id': book_id,
            })

    def get_statistics(self) -> dict:
        all_res = self._reservations.get_all()
        return {
            'total': len(all_res),
            'pending': sum(1 for r in all_res if r.status == ReservationStatus.PENDING),
            'ready': sum(1 for r in all_res if r.status == ReservationStatus.READY),
            'fulfilled': sum(1 for r in all_res if r.status == ReservationStatus.FULFILLED),
            'cancelled': sum(1 for r in all_res if r.status == ReservationStatus.CANCELLED),
        }
