"""Kill switch: STOP file + SIGINT/SIGTERM.

Checked before every pipeline step and before every external call.
One action stops everything: no new calls start, a `killed` event is
written to the trace, and the process exits cleanly.
"""
from __future__ import annotations

import os
import signal


class Killed(Exception):
    """Raised when the kill switch fires."""


class KillSwitch:
    def __init__(self, stop_file: str = "STOP"):
        self.stop_file = stop_file
        self._signal_stop = False

    def install_signal_handlers(self) -> None:
        def handler(signum, frame):  # noqa: ANN001
            self._signal_stop = True

        for sig in (signal.SIGINT, signal.SIGTERM):
            try:
                signal.signal(sig, handler)
            except (ValueError, OSError):
                pass  # not in main thread; file switch still works

    def triggered(self) -> bool:
        if self._signal_stop:
            return True
        return os.path.exists(self.stop_file)

    def check(self) -> None:
        if self.triggered():
            raise Killed("kill switch triggered")

    def request_stop(self) -> None:
        """Create the STOP file (used by `sentinel stop`)."""
        with open(self.stop_file, "w", encoding="utf-8") as fh:
            fh.write("stop requested\n")
