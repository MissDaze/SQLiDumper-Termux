#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Logger — coloured terminal output for SQLiDumper.
"""

import sys
import threading

_print_lock = threading.Lock()


class Logger:
    """Thread-safe coloured console logger."""

    C_RESET  = "\033[0m"
    C_RED    = "\033[91m"
    C_GREEN  = "\033[92m"
    C_YELLOW = "\033[93m"
    C_BLUE   = "\033[94m"
    C_PURPLE = "\033[95m"
    C_CYAN   = "\033[96m"
    C_WHITE  = "\033[97m"

    def _print(self, color: str, prefix: str, message: str):
        with _print_lock:
            sys.stdout.write(f"{color}[{prefix}] {message}{self.C_RESET}\n")
            sys.stdout.flush()

    def info(self, message: str):
        """Blue — general informational message."""
        self._print(self.C_BLUE, "*", message)

    def success(self, message: str):
        """Green — positive outcome."""
        self._print(self.C_GREEN, "+", message)

    def error(self, message: str):
        """Red — error or failure."""
        self._print(self.C_RED, "-", message)

    def warning(self, message: str):
        """Yellow — non-fatal warning."""
        self._print(self.C_YELLOW, "!", message)

    def vulnerable(self, message: str):
        """Purple — confirmed vulnerability."""
        self._print(self.C_PURPLE, "V", message)

    def found(self, message: str):
        """Cyan — URL discovered during dorking (live feed)."""
        self._print(self.C_CYAN, "~", message)

    def dump(self, message: str):
        """White — data extracted during dumping."""
        self._print(self.C_WHITE, "D", message)
