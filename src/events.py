class Event:
    """Base class for events."""
    pass

class UserRegistered(Event):
    """Event triggered when a user registers."""
    def __init__(self, user_id: int):
        self.user_id = user_id

class OrderPlaced(Event):
    """Event triggered when an order is placed."""
    def __init__(self, order_id: int):
        self.order_id = order_id
        