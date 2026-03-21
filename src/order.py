from __future__ import annotations
from typing import Any
from dataclasses import dataclass

from src.events import Event
from src.event_bus import EventBus

class InvalidTransition(Exception):
    """
    Raised when an invalid transition is attempted on an order.
    """
    pass

class IdempotencyChecker:
    """
    Prevent duplicate transitions for the same order.
    """
    def __init__(self) -> None:
        self._seen = set()


    def check(self, order_id: str, transition: str) -> bool:
        """
        Checks if the given order_id and transition_id combination has already been processed.
        If not, it adds the combination to the set and returns True. Otherwise, it returns False.
        """
        key = (order_id, transition)
        if key in self._seen:
            return False
        self._seen.add(key)
        return True
    

class OrderState:
    name: str = "Base"

    def pay(self, order: Order) -> None:
        raise InvalidTransition(f"Cannot pay for an order in state {self.name}")
    
    def ship(self, order: Order) -> None:
        raise InvalidTransition(f"Cannot ship an order in state {self.name}")
    
    def cancel(self, order: Order) -> None:
        raise InvalidTransition(f"Cannot cancel an order in state {self.name}")     
    

class Draft(OrderState):
    name = "Draft"

    def pay(self, order: Order) -> None:
        order._transition_to(Paid())
    

    def cancel(self, order: Order) -> None:
        order._transition_to(Cancelled())
        

class Paid(OrderState):
    name = "Paid"

    def ship(self, order: Order) -> None:
        order._transition_to(Shipped())     

    def cancel(self, order: Order) -> None:
        order._transition_to(Cancelled())
        

class Shipped(OrderState):
    name = "Shipped" 

class Cancelled(OrderState):
    name = "Cancelled"      


@dataclass
class OrderStateChanged(Event):
    order_id: str
    old_state: str
    new_state: str


class Order:
    def __init__(self, order_id: str, event_bus: EventBus, repo: Any, idempotency_checker: Any) -> None:
        self.id = order_id
        self._state: OrderState = Draft()
        self._bus = event_bus
        self._repo = repo
        self._idempotency = idempotency_checker


    @property
    def state(self) -> str:
        return self._state.name

    def pay(self) -> None:
        if not self._idempotency.check(self.id, "pay"):
            return
        self._state.pay(self)

    def ship(self) -> None:
        if not self._idempotency.check(self.id, "ship"):
            return
        self._state.ship(self)

    def cancel(self) -> None:
        if not self._idempotency.check(self.id, "cancel"):
            return  
        self._state.cancel(self)   

    def _transition_to(self, new_state: OrderState) -> None:
        old_state = self._state.name
        self._state = new_state

        self._repo.save(self)
        event = OrderStateChanged(
            order_id=self.id,
            old_state=old_state,
            new_state=new_state.name)
        
        self._bus.publish(event)