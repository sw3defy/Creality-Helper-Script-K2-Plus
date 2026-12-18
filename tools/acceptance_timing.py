"""Passive timing for a guarded menu controller. This module runs no commands."""

import re
import time


_ANSI = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")
_SUCCESS = re.compile(r"(?m)^[ \t]*UPDATE SUCCESSFUL[ \t]*$")
_PROMPT = "Select an option:"


class MenuTiming:
    def __init__(self, preparation_started, transfer_seconds, clock=time.monotonic):
        self.clock = clock
        self.started = preparation_started
        self.launched = clock()
        self.transfer_seconds = transfer_seconds
        self.confirmed = False
        self.ready = None
        self.output = ""

    def confirm_sent(self):
        self.confirmed = True

    def observe(self, chunk):
        """Return True once, only for a prompt following the success banner."""
        self.output += chunk.decode("utf-8", "replace")
        if len(self.output) > 4000000:
            raise ValueError("Menu output exceeds the diagnostic bound")
        if self.ready is not None or not self.confirmed:
            return False
        clean = _ANSI.sub("", self.output).replace("\r", "")
        success = _SUCCESS.search(clean)
        if success and clean.find(_PROMPT, success.end()) >= 0:
            self.ready = self.clock()
            return True
        return False

    def report(self, exit_code=None):
        now = self.clock()
        return {
            "success": bool(self.confirmed and self.ready is not None and exit_code == 0),
            "exit_code": exit_code,
            "external_transfer_seconds": round(self.transfer_seconds, 3),
            "preparation_to_ready_seconds": (
                round(self.ready - self.started, 3) if self.ready is not None else None),
            "launch_to_ready_seconds": (
                round(self.ready - self.launched, 3) if self.ready is not None else None),
            "elapsed_seconds": round(now - self.started, 3),
        }
