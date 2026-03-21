from dataclasses import dataclass
from typing import Any


@dataclass
class CommandMeta:
    command_id: str
    correlation_id: str


@dataclass
class CommandResult:
    ok: bool
    message: str
    data: Any = None


class Command:
    def __init__(self, meta: CommandMeta):
        self.meta = meta

    def execute(self, repo, idepotency_store, external_call):
        raise NotImplementedError
    
class PayOrder(Command):
    def __init__(self, order_id, amount, meta: CommandMeta):
        super().__init__(meta)
        self.order_id = order_id
        self.amount = amount    

    def execute(self, repo, idepotency_store, external_call):
        cached = idepotency_store.get(self.meta.command_id)
        if cached:
            return cached
        
        order  = repo.load(self.order_id)
        order.py()

        external_call("pay", self.order_id, self.amount)

        result = CommandResult(True, "Order paid", {"order_id": self.order_id})
        idepotency_store.store(self.meta.command_id, result)
        return result

class ShipOrder(Command):
    def __init__(self, order_id, carrier, meta: CommandMeta):
        super().__init__(meta)
        self.order_id = order_id
        self.carrier = carrier

    def execute(self, repo, idepotency_store, external_call):
        cached = idepotency_store.get(self.meta.command_id)
        if cached:
            return cached
        
        order  = repo.load(self.order_id)
        order.ship()

        external_call("ship", self.order_id, self.carrier)

        result = CommandResult(True, "Order shipped", {"order_id": self.order_id})
        idepotency_store.store(self.meta.command_id, result)
        return result
    
class CancelOrder(Command):
    def __init__(self, order_id, meta: CommandMeta):
        super().__init__(meta)
        self.order_id = order_id

    def execute(self, repo, idepotency_store, external_call):
        cached = idepotency_store.get(self.meta.command_id)
        if cached:
            return cached
        
        order  = repo.load(self.order_id)
        order.cancel()

        external_call("cancel", self.order_id, None)

        result = CommandResult(True, "Order cancelled", {"order_id": self.order_id})
        idepotency_store.store(self.meta.command_id, result)
        return result