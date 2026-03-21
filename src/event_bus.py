from collections import defaultdict
import logging  
from typing import Any, Callable, Dict, List, Tuple, Type


class EventBus:
    def __init__(self) -> None:
        self._subscriptions: Dict[Type[Any], List[Tuple[int, int, Callable]]] = defaultdict(list)
        self._counter: int = 0
        self.dead_letters: List[Tuple[Any, Callable, Exception]] = []


    def subscribe(self, event_type: Type[Any], handler: Callable, priority: int = 0) -> None:
        """Register a handler for a given event type with an optional priority."""
        self._counter += 1
        entry = (priority, self._counter, handler)
        self._subscriptions[event_type].append(entry)


    def unsubscribe(self, event_type: Type[Any], handler: Callable) -> None:
        """Unregister a handler for a given event type."""
        if event_type in self._subscriptions:
            self._subscriptions[event_type] = [
                entry for entry in self._subscriptions[event_type] if entry[2] != handler
            ]

    def publish(self, event: Any) -> None:
        """Publish an event to all registered handlers, ordered by priority."""
        event_type = type(event)
        if event_type in self._subscriptions:
            # Sort handlers by priority and registration order
            handlers = sorted(self._subscriptions[event_type], key=lambda x: (-x[0], x[1]))
            for _, _, handler in handlers:
                try:
                    handler(event)
                except Exception as e:
                    logging.error(f"Error handling event {event}: {e}")
                    self.dead_letters.append((event, handler, e))


