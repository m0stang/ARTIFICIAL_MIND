import heapq
from itertools import count
from copy import deepcopy


class EventQueue:

    def __init__(self, max_size=1000):
        self.queue = []
        self.sequence = count()
        self.max_size = max_size

    def enqueue(self, event):
        if not isinstance(event, dict):
            raise TypeError("Event must be a dictionary")

        priority = event.get("priority", 5)

        if not isinstance(priority, int) or isinstance(priority, bool):
            raise TypeError("Priority must be an integer")

        if not 1 <= priority <= 10:
            raise ValueError("Priority must be between 1 and 10")

        if len(self.queue) >= self.max_size:
            raise OverflowError("Event queue is full")

        item = (
            -priority,
            next(self.sequence),
            deepcopy(event)
        )

        heapq.heappush(self.queue, item)
        return True

    def dequeue(self):
        if not self.queue:
            return None

        return heapq.heappop(self.queue)[2]

    def size(self):
        return len(self.queue)

    def is_empty(self):
        return len(self.queue) == 0
