from src.order import Order, IdempotencyChecker, OrderStateChanged
from src.repo import OrderRepository
from src.idempotency import IdempotencyStore
from src.event_bus import EventBus
from src.commands import PayOrder, ShipOrder, CommandMeta
from src.command_bus import CommandBus
from src.processors import PayOrderProcessor, ShipOrderProcessor

def integration_demo():
    repo = OrderRepository()
    bus = EventBus()
    idempotency_checker = IdempotencyChecker(IdempotencyStore())
    idempotency_store = IdempotencyStore()
    command_bus = CommandBus()


    order = Order("order-1", bus, repo, idempotency_checker)
    repo.save(order)


    def auto_ship_handler(event):
        if event.new_state == "paid":
            cmd = ShipOrder(event.order_id, "UPS", CommandMeta("auto-ship", "C-123"))
            processor = ShipOrderProcessor(repo, idempotency_store, bus)
            processor.command = cmd
            command_bus.submit(processor)

    bus.subscribe(OrderStateChanged, auto_ship_handler)

    pay_cmd = PayOrder("order-1", 50, CommandMeta("cmd-pay", "C-123"))
    pay_processor = PayOrderProcessor(repo, idempotency_store, bus)
    pay_processor.command = pay_cmd
    command_bus.submit(pay_processor)

    command_bus.run_all()
    print("Final state:", repo.load("order-1").state)
    return repo.load("order-1").state

