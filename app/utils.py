import time
from functools import wraps

from app.logger import logger


class CallRateLimit:
    """
    Decorator that limits the number of function calls to `call_count` per `period` seconds.
    """

    def __init__(self, call_count, period):
        self.call_count = call_count
        self.period = period  # seconds
        self.num_calls = 0
        self.last_reset = time.time()

    def __call__(self, func):
        """
        Extend the behavior of the decorated function, forwarding function
        invocations previously called no sooner than a specified period of time.
        """

        @wraps(func)
        def wrapper(*args, **kwargs):
            period_remaining = self.__period_remaining()

            if period_remaining < 0:
                self.num_calls = 0
                self.last_reset = time.time()

            self.num_calls += 1

            if self.num_calls >= self.call_count:
                if period_remaining > 0:
                    logger.info(f"available {self.call_count = } excited. Waiting for {period_remaining = } seconds")
                    time.sleep(period_remaining)

                self.num_calls = 0
                self.last_reset = time.time()

            return func(*args, **kwargs)

        return wrapper

    def __period_remaining(self):
        """
        Return remaining time in current rate limit period.
        """
        elapsed = time.time() - self.last_reset
        return self.period - elapsed
