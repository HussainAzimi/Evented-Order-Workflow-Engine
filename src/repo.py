from typing import Dict

class OrderRepository:
    """A simple in-memory repository for storing order data."""

    def __init__(self):
        self._store = {}

    def save(self, order) -> None:
        self._store[order.id] = order
    
    def load(self, order_id: str):
        return self._store[order_id]

    def load_state(self, order_id):
        return self._store[order_id].state