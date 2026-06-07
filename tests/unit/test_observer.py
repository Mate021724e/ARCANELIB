import pytest
from src.services.observer import (
    LibraryEventBus, LibraryEvent, NotificationObserver,
    AuditObserver, ReservationNotifyObserver
)


class TestLibraryEventBus:
    def test_publish_notifies_subscriber(self):
        bus = LibraryEventBus()
        observer = NotificationObserver()
        bus.subscribe(LibraryEvent.BOOK_BORROWED, observer)
        bus.publish(LibraryEvent.BOOK_BORROWED, {'book_id': 'B1'})
        assert len(observer.get_notifications()) == 1

    def test_no_notification_without_subscription(self):
        bus = LibraryEventBus()
        observer = NotificationObserver()
        bus.publish(LibraryEvent.BOOK_BORROWED, {'book_id': 'B1'})
        assert len(observer.get_notifications()) == 0

    def test_logs_all_events(self):
        bus = LibraryEventBus()
        bus.publish(LibraryEvent.BOOK_BORROWED, {})
        bus.publish(LibraryEvent.BOOK_RETURNED, {})
        assert len(bus.get_event_log()) == 2

    def test_unsubscribe_stops_notifications(self):
        bus = LibraryEventBus()
        observer = NotificationObserver()
        bus.subscribe(LibraryEvent.BOOK_BORROWED, observer)
        bus.unsubscribe(LibraryEvent.BOOK_BORROWED, observer)
        bus.publish(LibraryEvent.BOOK_BORROWED, {})
        assert len(observer.get_notifications()) == 0

    def test_multiple_observers_notified(self):
        bus = LibraryEventBus()
        o1 = NotificationObserver()
        o2 = NotificationObserver()
        bus.subscribe(LibraryEvent.FINE_ISSUED, o1)
        bus.subscribe(LibraryEvent.FINE_ISSUED, o2)
        bus.publish(LibraryEvent.FINE_ISSUED, {'amount': 5.0})
        assert len(o1.get_notifications()) == 1
        assert len(o2.get_notifications()) == 1

    def test_clear_log(self):
        bus = LibraryEventBus()
        bus.publish(LibraryEvent.BOOK_BORROWED, {})
        bus.clear_log()
        assert len(bus.get_event_log()) == 0

    def test_duplicate_subscribe_ignored(self):
        bus = LibraryEventBus()
        o = NotificationObserver()
        bus.subscribe(LibraryEvent.BOOK_BORROWED, o)
        bus.subscribe(LibraryEvent.BOOK_BORROWED, o)
        bus.publish(LibraryEvent.BOOK_BORROWED, {})
        assert len(o.get_notifications()) == 1

    def test_publish_no_data(self):
        bus = LibraryEventBus()
        o = NotificationObserver()
        bus.subscribe(LibraryEvent.BOOK_AVAILABLE, o)
        bus.publish(LibraryEvent.BOOK_AVAILABLE)
        assert len(o.get_notifications()) == 1


class TestAuditObserver:
    def test_creates_log_entry(self):
        obs = AuditObserver()
        obs.on_event(LibraryEvent.BOOK_BORROWED, {'book_id': 'B1'})
        log = obs.get_log()
        assert len(log) == 1
        assert 'book_borrowed' in log[0]

    def test_multiple_events_logged(self):
        obs = AuditObserver()
        obs.on_event(LibraryEvent.BOOK_BORROWED, {})
        obs.on_event(LibraryEvent.BOOK_RETURNED, {})
        assert len(obs.get_log()) == 2


class TestReservationNotifyObserver:
    def test_captures_ready_event(self):
        obs = ReservationNotifyObserver()
        obs.on_event(LibraryEvent.RESERVATION_READY, {'reservation_id': 'R1'})
        assert len(obs.get_pending()) == 1

    def test_ignores_other_events(self):
        obs = ReservationNotifyObserver()
        obs.on_event(LibraryEvent.BOOK_BORROWED, {'book_id': 'B1'})
        assert len(obs.get_pending()) == 0

    def test_clear(self):
        obs = ReservationNotifyObserver()
        obs.on_event(LibraryEvent.RESERVATION_READY, {'reservation_id': 'R1'})
        obs.clear()
        assert len(obs.get_pending()) == 0


class TestNotificationObserverClear:
    def test_clear_notifications(self):
        from src.services.observer import NotificationObserver, LibraryEvent
        obs = NotificationObserver()
        obs.on_event(LibraryEvent.BOOK_BORROWED, {'user_id': 'u1'})
        assert len(obs.get_notifications()) == 1
        obs.clear()
        assert obs.get_notifications() == []
