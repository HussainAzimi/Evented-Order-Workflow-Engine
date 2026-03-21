import pytest

from src.commands import PayOrder, ShipOrder, CancelOrder, CommandMeta
from src.processors import PayOrderProcessor, ShipOrderProcessor, CancelOrderProcessor
from src.repo import OrderRepository
from src.idempotency import IdempotencyStore
from src.order import Order, IdempotencyChecker
from src.event_bus import EventBus


def setup_order():
    repo = OrderRepository()
    bus = EventBus()
    idempotency_checker = IdempotencyChecker()
    idempotency_store = IdempotencyStore()

    order = Order("order-1", bus, repo, idempotency_checker)
    repo.save(order)
    return repo, bus, idempotency_store, order


def test_pay_validation_failure():
    repo, bus, store, order = setup_order()
    processor = PayOrderProcessor(repo, store, bus)
    command = PayOrder("order-1", -5, CommandMeta("cmd-1", "corr"))
    result = processor.handle(command)

    assert not result.ok
    assert order.state == "Draft"

def test_ship_validation_failure():
    repo, bus, store, order = setup_order()
    processor = ShipOrderProcessor(repo, store, bus)
    command = ShipOrder("order-1", "", CommandMeta("cmd-2", "corr"))
    result = processor.handle(command)

    assert not result.ok
    assert order.state == "Draft"


def test_idempotency_short_circuits():
    repo, bus, store, order = setup_order()
    processor = PayOrderProcessor(repo, store, bus)

    events =  []
    bus.subscribe(dict, lambda event: events.append(event))
    command = PayOrder("order-1", 100, CommandMeta("cmd-3", "corr"))
    
    # First call - should process normally
    result1 = processor.handle(command)
    result2 = processor.handle(command)

    assert result1 == result2
    assert len(events) == 1

def test_successful_payment_publishes_event():
    repo, bus, store, order = setup_order()
    processor = PayOrderProcessor(repo, store, bus)

    events = []
    bus.subscribe(dict, lambda event: events.append(event))
    command = PayOrder("order-1", 50, CommandMeta("cmd-4", "corr"))

    result = processor.handle(command)

    assert result.ok
    assert len(events) == 1
    assert events[0]["type"] == "OrderPaid"
    