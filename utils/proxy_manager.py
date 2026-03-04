#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import requests
import random
from concurrent.futures import ThreadPoolExecutor

class ProxyManager:
    """Manages loading, testing, and providing proxies."""

    def __init__(self, config, logger):
        self.config = config
        self.logger = logger
        self.proxies = []
        self.working_proxies = []

    def load_from_file(self, file_path):
        """Loads a list of proxies from a file."""
        try:
            with open(file_path, "r") as f:
                self.proxies = [line.strip() for line in f if line.strip()]
            self.logger.info(f"Loaded {len(self.proxies)} proxies from {file_path}")
            return True
        except FileNotFoundError:
            self.logger.error(f"Proxy file not found: {file_path}")
            return False

    def _test_proxy(self, proxy):
        """Tests a single proxy."""
        try:
            proxy_dict = {"http": f"http://{proxy}", "https": f"https://{proxy}"}
            response = requests.get("https://api.ipify.org", proxies=proxy_dict, timeout=self.config.get("timeout"))
            if response.status_code == 200:
                self.logger.success(f"Proxy working: {proxy}")
                return proxy
        except requests.RequestException:
            self.logger.warning(f"Proxy failed: {proxy}")
            return None
        return None

    def test_proxies(self):
        """Tests all loaded proxies and keeps the working ones."""
        self.logger.info(f"Testing {len(self.proxies)} proxies...")
        self.working_proxies = []
        with ThreadPoolExecutor(max_workers=self.config.get("threads")) as executor:
            futures = [executor.submit(self._test_proxy, proxy) for proxy in self.proxies]
            for future in futures:
                result = future.result()
                if result:
                    self.working_proxies.append(result)
        
        self.logger.success(f"Found {len(self.working_proxies)} working proxies.")
        # Update the main config with working proxies
        self.config.set("proxies", self.working_proxies)

    def get_proxy(self):
        """Returns a random proxy from the list of working proxies."""
        if not self.working_proxies:
            return None
        proxy = random.choice(self.working_proxies)
        return {"http": f"http://{proxy}", "https": f"https://{proxy}"}
