"""One in-flight inference per lane, with no waiting queue."""

from concurrent.futures import Future, TimeoutError
from threading import BoundedSemaphore, Thread


class InferenceLane:
    def __init__(self):
        self._slot = BoundedSemaphore()

    def run(self, function, seconds):
        if not self._slot.acquire(blocking=False):
            return "BUSY", None
        future = Future()

        def work():
            try:
                value = function()
            except Exception:
                outcome = "FAILED", None
            else:
                outcome = "READY", value
            finally:
                self._slot.release()
            future.set_result(outcome)

        try:
            Thread(target=work, daemon=True, name="rehearsal-b-inference").start()
        except RuntimeError:
            self._slot.release()
            return "FAILED", None
        try:
            return future.result(timeout=seconds)
        except TimeoutError:
            return "TIMEOUT", None
