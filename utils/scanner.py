#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Scanner — multi-threaded SQL injection detector.

Checks each URL parameter for:
  • Error-based injection  (looks for DB error strings in the response)
  • Time-based blind injection  (measures response delay after SLEEP())
"""

import time
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urlparse, parse_qs, urlencode, urlunparse


class Scanner:
    """Scans a list of URLs for SQL injection vulnerabilities."""

    def __init__(self, config, logger, proxy_manager):
        self.config        = config
        self.logger        = logger
        self.proxy_manager = proxy_manager
        self.ua            = self.config.get("user_agent")
        self.timeout       = self.config.get("timeout", 20)
        self.error_payloads = self.config.get("sql_payloads", {}).get("error_based", [])
        self.blind_payloads = self.config.get("sql_payloads", {}).get("blind_based", [])
        self.error_patterns = self.config.get("error_patterns", [])
        self.sleep_time     = self.config.get("blind_sleep_time", 5)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _inject(self, url: str, param: str, value: str) -> str:
        """Build an injected URL and return the response body."""
        parsed = urlparse(url)
        params = parse_qs(parsed.query, keep_blank_values=True)
        params[param] = [value]
        new_q = urlencode(params, doseq=True)
        injected = urlunparse(parsed._replace(query=new_q))
        try:
            proxy = self.proxy_manager.get_proxy()
            resp  = requests.get(
                injected,
                headers={"User-Agent": self.ua},
                proxies=proxy,
                timeout=self.timeout,
                allow_redirects=True,
            )
            return resp.text
        except requests.RequestException:
            return ""

    def _check_error(self, url: str, param: str, original: str):
        """Return a vuln dict if an error-based payload triggers a DB error."""
        for payload in self.error_payloads:
            html = self._inject(url, param, original + payload)
            for pattern in self.error_patterns:
                if pattern in html.lower():
                    return {
                        "url":       url,
                        "type":      "Error-based",
                        "parameter": param,
                        "payload":   payload,
                    }
        return None

    def _check_blind(self, url: str, param: str, original: str):
        """Return a vuln dict if a SLEEP() payload causes a measurable delay."""
        for tmpl in self.blind_payloads:
            payload = tmpl.format(sleep_time=self.sleep_time)
            t0 = time.time()
            self._inject(url, param, original + payload)
            elapsed = time.time() - t0
            if elapsed >= self.sleep_time:
                return {
                    "url":       url,
                    "type":      "Blind-based",
                    "parameter": param,
                    "payload":   payload,
                }
        return None

    def _scan_one(self, url: str):
        """Scan a single URL across all its parameters."""
        self.logger.info(f"Scanning: {url}")
        try:
            parsed = urlparse(url)
            params = parse_qs(parsed.query, keep_blank_values=True)
            for param, values in params.items():
                original = values[0] if values else ""
                result = self._check_error(url, param, original)
                if result:
                    return result
                result = self._check_blind(url, param, original)
                if result:
                    return result
        except Exception as exc:
            self.logger.warning(f"Error scanning {url}: {exc}")
        return None

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def scan_targets(self, targets: list) -> list:
        """
        Scan a list of URLs in parallel.

        Returns
        -------
        list[dict]
            One dict per confirmed vulnerability.
        """
        vulns = []
        threads = self.config.get("threads", 10)
        with ThreadPoolExecutor(max_workers=threads) as pool:
            futures = {pool.submit(self._scan_one, url): url for url in targets}
            for fut in as_completed(futures):
                try:
                    result = fut.result()
                    if result:
                        vulns.append(result)
                        self.logger.vulnerable(
                            f'FOUND: {result["url"]}  [{result["type"]}]  '
                            f'param={result["parameter"]}'
                        )
                except Exception as exc:
                    self.logger.error(f"Thread error: {exc}")
        return vulns
