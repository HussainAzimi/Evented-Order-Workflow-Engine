from typing import Set, Tuple

class IdempotencyStore:
    def __init__(self) -> None:
        self._results = {}

    def get(self, command_id):
        return self._results.get(command_id)


    def store(self, command_id, result):
        self._results[command_id] = result