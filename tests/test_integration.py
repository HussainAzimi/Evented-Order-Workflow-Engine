from src.integration_demo import integration_demo
from src.order import OrderStateChanged, IdempotencyChecker, Order
from src.event_bus import EventBus
from src.repo import OrderRepository
from src.idempotency import IdempotencyStore
from src.commands import PayOrder, ShipOrder, CommandMeta
from src.processors import PayOrderProcessor, ShipOrderProcessor
from src.command_bus import CommandBus


def test_integration_auto_ship():
    repo = OrderRepository()
    bus = EventBus()
    idempotency_checker = IdempotencyChecker()
    idempotency_store = IdempotencyStore()
    command_bus = CommandBus()

    events = []
    bus.subscribe(OrderStateChanged, lambda event: events.append(event))

    order = Order("order-1", bus, repo, idempotency_checker)
    repo.save(order)

    def auto_ship_handler(event):
        if event.new_state == "Paid":
            cmd = ShipOrder(event.order_id, "UPS", CommandMeta("auto-ship", "C-123"))
            processor = ShipOrderProcessor(repo , idempotency_store, bus)
            processor.command = cmd
            command_bus.submit(processor)

    bus.subscribe(OrderStateChanged, auto_ship_handler)

    pay_cmd = PayOrder("order-1", 50, CommandMeta("cmd-pay", "C-123"))
    pay_processor = PayOrderProcessor(repo, idempotency_store, bus)
    pay_processor.command = pay_cmd
    command_bus.submit(pay_processor)

    command_bus.run_all()

    assert repo.load("order-1").state == "Shipped"
    assert any(e.new_state == "Paid" for e in events)
    assert any(e.new_state == "Shipped" for e in events)
    assert "C-123" in pay_cmd.meta.correlation_id
