#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
save_prompt — interactive prompt that asks the user where to save dump output.

On Termux the default suggestion is /sdcard/SQLiDumper so the files land in
the Android shared storage where they are easy to access from a file manager.
On a regular Linux system it defaults to ./sqlidumper_output.
"""

import os
import sys
import platform


def _default_path() -> str:
    """Return a sensible default save directory for the current platform."""
    # Detect Termux by checking for its characteristic prefix in PATH
    if "com.termux" in os.environ.get("PATH", ""):
        return "/sdcard/SQLiDumper"
    return os.path.join(os.getcwd(), "sqlidumper_output")


def ask_save_path(logger) -> str:
    """
    Prompt the user for a save directory.

    If the user presses Enter without typing anything the default path is used.
    The directory is created (including parents) if it does not already exist.

    Returns
    -------
    str
        Absolute path to the directory where dump files should be written.
    """
    default = _default_path()
    print()
    print(f"\033[97m{'─' * 60}\033[0m")
    print(f"\033[97m  SAVE LOCATION\033[0m")
    print(f"\033[97m{'─' * 60}\033[0m")
    print(f"  Default: \033[92m{default}\033[0m")
    print()

    while True:
        try:
            raw = input(
                f"\033[93m  Enter save path (or press Enter for default): \033[0m"
            ).strip()
        except (EOFError, KeyboardInterrupt):
            print()
            logger.warning("Interrupted — using default path.")
            raw = ""

        path = raw if raw else default
        path = os.path.expanduser(path)   # expand ~ on Linux/Termux

        try:
            os.makedirs(path, exist_ok=True)
            logger.success(f"Output directory: {path}")
            return path
        except OSError as exc:
            logger.error(f"Cannot create directory '{path}': {exc}")
            logger.warning("Please enter a valid writable path.")
