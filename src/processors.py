from dataclasses import dataclass
from typing import Any

from src.commands import CommandMeta, CommandResult
from src.order import Order
from src.idempotency import IdempotencyStore
from src.repo import OrderRepository
from src.event_bus import EventBus


class Processor:
    def __init__(self, repo: OrderRepository, idempotency: IdempotencyStore, event_bus: EventBus):
        self.repo = repo
        self.idempotency = idempotency
        self.event_bus = event_bus

    def handle(self, command):
        try:
            error = self.validate(command)
            if error:
                return CommandResult(False, error)
            
            cached = self.idempotency.get(command.meta.command_id)
            if cached:
                return cached
            

            result = self.perform(command)
            if result.ok:
                self.publish_events(command, result)

            self.idempotency.store(command.meta.command_id, result)

            return result
        
        except Exception as ex:
            return CommandResult(False, f"Exception: {ex}")
        

    def validate(self, command) -> str | None:
        return None
    
    def perfom(self, command) -> CommandResult:
        raise NotImplementedError()
    
    def publish_events(self, command, result):
        pass

class PayOrderProcessor(Processor):
    def validate(self, command):
        if command.amount <= 0:
            return "Amount must be greater than 0"
        return None
    
    def perform(self, command):
        order = self.repo.load(command.order_id)
        order.pay()
        self.repo.save(order)
        return CommandResult(True, "Order paid successfully", {"order_id": command.order_id})
    
    def publish_events(self, command, result):
        self.event_bus.publish({
            "type": "OrderPaid",
            "order_id": command.order_id,
            "amount": command.amount
        })

class ShipOrderProcessor(Processor):

    def validate(self, command):
        if not command.carrier:
            return "Carrier is required"
        return None
    
    def perform(self, command):
        order = self.repo.load(command.order_id)
        order.ship()
        self.repo.save(order)
        return CommandResult(True, "Order shipped successfully", {"order_id": command.order_id})
        
    
    def publish_events(self, command, result):
        self.event_bus.publish({
            "type": "OrderShipped",     
            "order_id": command.order_id,
            "carrier": command.carrier  
        })

class CancelOrderProcessor(Processor):
    def validate(self, command):
        return None
    
    def perform(self, command):
        order = self.repo.load(command.order_id)
        order.cancel()
        self.repo.save(order)
        return CommandResult(True, "Order cancelled successfully", {"order_id": command.order_id})
    
    def publish_events(self, command, result):
        self.event_bus.publish({
            "type": "OrderCancelled",
            "order_id": command.order_id
        })