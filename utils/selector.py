#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Selector — interactive URL selection menu.

After dorking completes the user is presented with a numbered list of every
harvested URL and can choose to:
  A  — scan ALL of them
  1,3,5-8  — scan a specific subset (comma-separated numbers or ranges)
  Q  — quit without scanning
"""

import sys


def _parse_selection(raw: str, max_idx: int) -> list[int]:
    """
    Parse a selection string like "1,3,5-8,12" into a sorted list of
    zero-based indices.  Returns an empty list on any parse error.
    """
    indices = set()
    parts = [p.strip() for p in raw.split(",") if p.strip()]
    for part in parts:
        if "-" in part:
            bounds = part.split("-", 1)
            try:
                lo = int(bounds[0].strip())
                hi = int(bounds[1].strip())
                for i in range(lo, hi + 1):
                    if 1 <= i <= max_idx:
                        indices.add(i - 1)   # convert to 0-based
            except ValueError:
                return []
        else:
            try:
                i = int(part)
                if 1 <= i <= max_idx:
                    indices.add(i - 1)
            except ValueError:
                return []
    return sorted(indices)


def select_urls(urls: list, logger) -> list:
    """
    Display the harvested URL list and prompt the user to choose which
    ones to scan.

    Parameters
    ----------
    urls : list[str]
        All URLs harvested during dorking.
    logger : Logger
        Logger instance for styled output.

    Returns
    -------
    list[str]
        The subset of URLs the user wants to scan (may be all of them).
    """
    if not urls:
        logger.error("No URLs to select from.")
        return []

    # ---- Print numbered list ----
    print()
    print(f"\033[97m{'─' * 60}\033[0m")
    print(f"\033[97m  HARVESTED URLS  ({len(urls)} found)\033[0m")
    print(f"\033[97m{'─' * 60}\033[0m")
    for idx, url in enumerate(urls, start=1):
        print(f"\033[96m  [{idx:>4}]\033[0m  {url}")
    print(f"\033[97m{'─' * 60}\033[0m")
    print()

    # ---- Prompt ----
    print("\033[93m  Options:\033[0m")
    print("    \033[92mA\033[0m  — Scan ALL URLs")
    print("    \033[92m1,3,5-8\033[0m  — Scan selected URLs (numbers or ranges)")
    print("    \033[91mQ\033[0m  — Quit")
    print()

    while True:
        try:
            raw = input("\033[93m  Your choice: \033[0m").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            logger.warning("Interrupted — exiting.")
            sys.exit(0)

        if not raw:
            continue

        if raw.upper() == "Q":
            logger.warning("User chose to quit.")
            sys.exit(0)

        if raw.upper() == "A":
            logger.info(f"Scanning all {len(urls)} URL(s).")
            return list(urls)

        indices = _parse_selection(raw, len(urls))
        if not indices:
            logger.warning(
                "Invalid selection. Enter 'A' for all, 'Q' to quit, "
                "or numbers/ranges like  1,3,5-8"
            )
            continue

        selected = [urls[i] for i in indices]
        logger.info(f"Selected {len(selected)} URL(s) to scan.")
        return selected
