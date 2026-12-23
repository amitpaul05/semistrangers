import time
from collections import deque


class FrameLimiter:
    MAX_FRAMES = 40
    WINDOW_SECONDS = 10

    def __init__(self):
        self._sent_at = deque(maxlen=self.MAX_FRAMES)

    def allow(self) -> bool:
        now = time.monotonic()
        if len(self._sent_at) == self.MAX_FRAMES and (
            now - self._sent_at[0] < self.WINDOW_SECONDS
        ):
            return False
        self._sent_at.append(now)
        return True
