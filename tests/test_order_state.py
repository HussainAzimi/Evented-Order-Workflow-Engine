import pytest

from src.event_bus import EventBus
from src.order import Order, InvalidTransition, OrderStateChanged, IdempotencyChecker
from src.repo import OrderRepository


@pytest.fixture
def event_bus():
    return EventBus()


@pytest.fixture
def repo():
    return OrderRepository()


@pytest.fixture
def idempotency():
    return IdempotencyChecker()


@pytest.fixture
def order(event_bus, repo, idempotency):
    return Order("order-1", event_bus, repo, idempotency)

def test_draft_to_paid(order, repo):
    order.pay()
    assert order.state == "Paid"
    assert repo.load_state(order.id) == "Paid"


def test_invalid_transition_draft_ship(order):
    with pytest.raises(InvalidTransition):
        order.ship()


def test_state_change_event_published(event_bus, repo, idempotency):
    events = []

    def handler(evt):
        events.append((evt.old_state, evt.new_state))

    event_bus.subscribe(OrderStateChanged, handler)

    order = Order("order-2", event_bus, repo, idempotency)
    order.pay()

    assert events == [("Draft", "Paid")]

def test_paid_to_shipped(event_bus, repo, idempotency):
    order = Order("order-3", event_bus, repo, idempotency)
    order.pay()
    order.ship()
    assert order.state == "Shipped"


def test_idempotency_prevents_duplicate_transition(event_bus, repo, idempotency):
    events = []

    def handler(evt):
        events.append((evt.old_state, evt.new_state))

    event_bus.subscribe(OrderStateChanged, handler)

    order = Order("order-4", event_bus, repo, idempotency)

    order.pay()
    order.pay() 

    assert order.state == "Paid"
    assert events == [("Draft", "Paid")]
