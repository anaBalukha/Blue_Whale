"""Process-local request budget for the HTTP interface."""

import math
import time

from collections import deque
from threading import Lock


MAX_REQUESTS = 10
WINDOW_SECONDS = 60


class RequestLimiter:
    def __init__(
        self,
        limit=MAX_REQUESTS,
        window=WINDOW_SECONDS,
        clock=time.monotonic,
    ):
        if limit < 1 or window <= 0:
            raise ValueError("Invalid rate limit configuration")

        self.limit = limit
        self.window = window
        self.clock = clock
        self.requests = deque()
        self.lock = Lock()

    def admit(self):
        """Return allowed status and retry delay."""

        with self.lock:
            now = self.clock()
            cutoff = now - self.window

            while (
                self.requests
                and self.requests[0] <= cutoff
            ):
                self.requests.popleft()

            if len(self.requests) >= self.limit:
                remaining = (
                    self.requests[0] + self.window - now
                )

                return False, max(1, math.ceil(remaining))

            self.requests.append(now)

            return True, 0
