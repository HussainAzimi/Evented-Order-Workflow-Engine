import pytest

from src.event_bus import EventBus
from src.events import Event


class DummyEvent(Event):
    def __init__(self, name: str):
        self.name = name


def test_priority_ordering():
    bus = EventBus()
    results = []

    def handler_low(event):
        results.append(('handler_low', event.name))

    def handler_high_first(event):
        results.append(('handler_high_first', event.name))

    def handler_high_second(event):
        results.append(('handler_high_second', event.name))

    # Subscribe handlers with different priorities
    bus.subscribe(DummyEvent, handler_low, priority=0)
    bus.subscribe(DummyEvent, handler_high_first, priority=10)
    bus.subscribe(DummyEvent, handler_high_second, priority=10)

    bus.publish(DummyEvent("Test"))

    assert results == [
        ('handler_high_first', 'Test'),
        ('handler_high_second', 'Test'),
        ('handler_low', 'Test'),
    ]


def test_unsubscribe_removes_handler():
    bus = EventBus()
    results = []

    def handler_a(event):
        results.append(event.name)

    def handler_b(event):
        results.append(event.name)

    bus.subscribe(DummyEvent, handler_a, priority=5)
    bus.subscribe(DummyEvent, handler_b, priority=5)

    # Unsubscribe handler_a
    bus.unsubscribe(DummyEvent, handler_a)

    bus.publish(DummyEvent("After Unsubscribe"))

    assert results == ["After Unsubscribe"]  # Only handler_b should run


def test_exceptions_are_isolated_and_dead_lettered():
    bus = EventBus()
    results = []

    def handler_success(event):
        results.append('success')

    def handler_fail(event):
        results.append('fail')
        raise ValueError("Handler failed")

    # Higher priority runs first
    bus.subscribe(DummyEvent, handler_success, priority=0)
    bus.subscribe(DummyEvent, handler_fail, priority=5)

    event = DummyEvent("Test Exception")
    bus.publish(event)

    # fail runs first, then success
    assert results == ['fail', 'success']

    # Dead letters should contain the failure
    assert len(bus.dead_letters) == 1
    dead_event, dead_handler, dead_exception = bus.dead_letters[0]

    assert dead_event == event
    assert dead_handler == handler_fail
    assert isinstance(dead_exception, ValueError)
    assert str(dead_exception) == "Handler failed"
