import pytest
from src.commands import (
    PayOrder,
    ShipOrder,
    CancelOrder,
    CommandMeta,
    CommandResult    
)

from src.idempotency import IdempotencyStore
from src.repo import OrderRepository
from src.order import Order, IdempotencyChecker
from src.event_bus import EventBus

def test_duplicate_commands_do_not_repeat_side_effects():
    calls = []

    def external_call(action, order_id, data):
        calls.append((action, order_id, data))


        repo = OrderRepository()
        bus = EventBus()
        idempotency_checker = IdempotencyChecker()
        idempotency_store = IdempotencyStore()

        order = Order("old", bus, repo, idempotency_checker)
        repo.save(order)

        meta = CommandMeta("cmd-1", "corr-1")
        cmd = PayOrder("old", 100, meta)

        result1 = cmd.execute(repo, idempotency_store, external_call)
        result2 = cmd.execute(repo, idempotency_store, external_call)

        assert result1 == result2
        assert len(calls) == 1
        