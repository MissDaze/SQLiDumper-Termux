#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Dorker — parallel multi-dork URL harvester.

Each (dork, engine) pair runs in its own thread.  As soon as a URL is
extracted it is printed to the terminal and added to the shared result set,
so the user sees results flowing in real-time rather than waiting for all
threads to finish.
"""

import re
import threading
import requests
from urllib.parse import quote_plus, unquote
from bs4 import BeautifulSoup
from concurrent.futures import ThreadPoolExecutor, as_completed


class Dorker:
    """Harvests target URLs from search engines using one or many dorks in parallel."""

    # Patterns that indicate a URL carries injectable parameters
    _PARAM_RE = re.compile(r"https?://[^\s\"'<>]+\?[^\s\"'<>]+=")
    # Strip Google/Bing redirect wrappers
    _REDIRECT_RE = re.compile(r"[?&](?:url|q|u)=([^&]+)")

    def __init__(self, config, logger, proxy_manager):
        self.config = config
        self.logger = logger
        self.proxy_manager = proxy_manager
        self.user_agent = self.config.get("user_agent")
        # Thread-safe container for discovered URLs
        self._found_lock = threading.Lock()
        self._found: set = set()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _extract_urls(self, html: str) -> list:
        """Pull candidate URLs out of a search-results page."""
        soup = BeautifulSoup(html, "html.parser")
        urls = []
        for tag in soup.find_all("a", href=True):
            href = tag["href"]
            # Unwrap redirect links (Google, Bing, etc.)
            m = self._REDIRECT_RE.search(href)
            if m:
                href = unquote(m.group(1))
            if self._PARAM_RE.match(href):
                urls.append(href)
        return urls

    def _fetch_page(self, url: str) -> str | None:
        """Fetch a single page, optionally via a rotating proxy."""
        try:
            proxy = self.proxy_manager.get_proxy()
            resp = requests.get(
                url,
                headers={"User-Agent": self.user_agent},
                proxies=proxy,
                timeout=self.config.get("timeout", 20),
                allow_redirects=True,
            )
            if resp.status_code == 200:
                return resp.text
            self.logger.warning(f"HTTP {resp.status_code} — {url[:80]}")
        except requests.RequestException as exc:
            self.logger.warning(f"Request error: {exc}")
        return None

    # ------------------------------------------------------------------
    # Per-(dork, engine) worker
    # ------------------------------------------------------------------

    def _search_one(self, engine: str, dork: str) -> int:
        """
        Search one engine for one dork across all configured pages.
        Prints each new URL immediately as it is found.
        Returns the count of new URLs discovered.
        """
        templates = self.config.get("search_engines", {})
        tmpl = templates.get(engine)
        if not tmpl:
            return 0

        page_limit = self.config.get("dork_page_limit", 5)
        new_count = 0

        for page_idx in range(page_limit):
            # Different engines use different pagination offsets
            page_num = page_idx * 10 if engine in ("google", "bing") else page_idx * 10
            search_url = tmpl.format(dork=quote_plus(dork), page=page_num)

            html = self._fetch_page(search_url)
            if html is None:
                break  # Engine blocked or network error — stop paging

            for url in self._extract_urls(html):
                with self._found_lock:
                    if url not in self._found:
                        self._found.add(url)
                        new_count += 1
                        # Live print — thread-safe because print() releases GIL
                        self.logger.found(f"[{engine}] {url}")

        return new_count

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def search(self, dorks: list) -> list:
        """
        Search all configured engines for every dork simultaneously.

        Parameters
        ----------
        dorks : list[str]
            One or more dork strings.

        Returns
        -------
        list[str]
            Deduplicated list of harvested URLs (also printed live).
        """
        self._found.clear()
        engines = list(self.config.get("search_engines", {}).keys())
        max_workers = self.config.get("threads", 10)

        # Build the full job list: every (engine, dork) combination
        jobs = [(engine, dork) for dork in dorks for engine in engines]
        self.logger.info(
            f"Launching {len(jobs)} search job(s) "
            f"({len(dorks)} dork(s) × {len(engines)} engine(s)) "
            f"with {max_workers} threads..."
        )

        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            futures = {
                pool.submit(self._search_one, engine, dork): (engine, dork)
                for engine, dork in jobs
            }
            for fut in as_completed(futures):
                engine, dork = futures[fut]
                try:
                    count = fut.result()
                    if count:
                        self.logger.success(
                            f"[{engine}] '{dork[:40]}' — +{count} new URL(s)"
                        )
                except Exception as exc:
                    self.logger.error(f"[{engine}] '{dork[:40]}' failed: {exc}")

        return list(self._found)
