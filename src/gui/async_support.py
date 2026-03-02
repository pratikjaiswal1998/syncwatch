import asyncio
import threading
from typing import Any


class AsyncRunner:
    """Manages a background asyncio event loop for running coroutines from tkinter."""

    def __init__(self):
        self._loop = asyncio.new_event_loop()
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()

    def _run_loop(self):
        asyncio.set_event_loop(self._loop)
        self._loop.run_forever()

    def run(self, coro) -> Any:
        """Schedule a coroutine on the background loop. Returns a Future."""
        return asyncio.run_coroutine_threadsafe(coro, self._loop)

    def run_in_executor(self, fn, *args):
        """Run a blocking function in the loop's executor."""
        return asyncio.run_coroutine_threadsafe(
            self._loop.run_in_executor(None, fn, *args), self._loop
        )

    def stop(self):
        """Stop the background event loop."""
        self._loop.call_soon_threadsafe(self._loop.stop)

    @property
    def loop(self) -> asyncio.AbstractEventLoop:
        return self._loop
