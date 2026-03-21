from collections import deque

class CommandBus:
    def __init__(self):
        self._queue = deque()
        self.dead_letter = []

    def submit(self, processor):
        self._queue.append(processor)

    def run_all(self):
        while self._queue:
            processor = self._queue.popleft()
            result = processor.handle(processor.command)

            if not result.ok:
                self.dead_letter.append((processor, result))
