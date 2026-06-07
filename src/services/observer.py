from abc import ABC, abstractmethod
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List


class LibraryEvent(Enum):
    BOOK_AVAILABLE = "book_available"
    BOOK_BORROWED = "book_borrowed"
    BOOK_RETURNED = "book_returned"
    BOOK_RESERVED = "book_reserved"
    RESERVATION_READY = "reservation_ready"
    RESERVATION_CANCELLED = "reservation_cancelled"
    USER_BLOCKED = "user_blocked"
    USER_UNBLOCKED = "user_unblocked"
    FINE_ISSUED = "fine_issued"
    FINE_PAID = "fine_paid"
    LOAN_OVERDUE = "loan_overdue"
    LOAN_EXTENDED = "loan_extended"


class ILibraryObserver(ABC):
    @abstractmethod
    def on_event(self, event: LibraryEvent, data: Dict[str, Any]) -> None: ...


class LibraryEventBus:
    def __init__(self):
        self._observers: Dict[LibraryEvent, List[ILibraryObserver]] = {}
        self._event_log: List[Dict] = []

    def subscribe(self, event: LibraryEvent, observer: ILibraryObserver) -> None:
        if event not in self._observers:
            self._observers[event] = []
        if observer not in self._observers[event]:
            self._observers[event].append(observer)

    def unsubscribe(self, event: LibraryEvent, observer: ILibraryObserver) -> None:
        if event in self._observers:
            self._observers[event] = [o for o in self._observers[event] if o is not observer]

    def publish(self, event: LibraryEvent, data: Dict[str, Any] = None) -> None:
        payload = data or {}
        self._event_log.append({'event': event, 'data': payload})
        for observer in self._observers.get(event, []):
            observer.on_event(event, payload)

    def get_event_log(self) -> List[Dict]:
        return list(self._event_log)

    def clear_log(self) -> None:
        self._event_log.clear()


class NotificationObserver(ILibraryObserver):
    def __init__(self):
        self.notifications: List[Dict] = []

    def on_event(self, event: LibraryEvent, data: Dict[str, Any]) -> None:
        self.notifications.append({'event': event, 'data': data})

    def get_notifications(self) -> List[Dict]:
        return list(self.notifications)

    def clear(self) -> None:
        self.notifications.clear()


class AuditObserver(ILibraryObserver):
    def __init__(self):
        self.audit_log: List[str] = []

    def on_event(self, event: LibraryEvent, data: Dict[str, Any]) -> None:
        entry = f"[{datetime.now().isoformat()}] {event.value}: {data}"
        self.audit_log.append(entry)

    def get_log(self) -> List[str]:
        return list(self.audit_log)


class ReservationNotifyObserver(ILibraryObserver):
    def __init__(self):
        self.pending_notifications: List[Dict] = []

    def on_event(self, event: LibraryEvent, data: Dict[str, Any]) -> None:
        if event == LibraryEvent.RESERVATION_READY:
            self.pending_notifications.append(data)

    def get_pending(self) -> List[Dict]:
        return list(self.pending_notifications)

    def clear(self) -> None:
        self.pending_notifications.clear()
