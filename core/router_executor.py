#!/usr/bin/env python3
"""
core/router_executor.py — Ollama API executor with retry chain
GenXi Wingman Pro

Executes model requests via Ollama API with:
  - Configurable timeout
  - Retry chain (3 attempts)
  - Error handling
"""

import asyncio
import logging
import aiohttp
from typing import Dict, Optional

logger = logging.getLogger("m4a.router_executor")


class RouterExecutor:
    """Execute model requests via Ollama API with retry chain."""

    def __init__(self, timeout: int = 60):
        self.timeout = timeout
        self.endpoints = {
            "qwen3.5-4b": "http://127.0.0.1:11434",
            "qwen3.6-35b": "http://127.0.0.1:8081",
            "qwen3.8-27b-uncensored": "http://127.0.0.1:8081",
            "deepseek-r1-qwen3-8b": "http://127.0.0.1:11434",
        }

    async def execute(self, model: str, prompt: str) -> Dict:
        """Execute a model request with retry chain."""
        endpoint = self.endpoints.get(model, "http://127.0.0.1:11434")
        retries = 3

        for attempt in range(retries):
            try:
                async with aiohttp.ClientSession() as session:
                    payload = {
                        "model": model,
                        "prompt": prompt,
                        "stream": False,
                    }
                    async with session.post(
                        f"{endpoint}/api/generate",
                        json=payload,
                        timeout=aiohttp.ClientTimeout(total=self.timeout),
                    ) as response:
                        if response.status == 200:
                            data = await response.json()
                            return {
                                "success": True,
                                "response": data.get("response", ""),
                                "model": model,
                                "attempts": attempt + 1,
                            }
                        else:
                            logger.warning(f"Attempt {attempt+1} failed: {response.status}")
            except Exception as e:
                logger.warning(f"Attempt {attempt+1} error: {e}")

            if attempt < retries - 1:
                await asyncio.sleep(1)

        return {
            "success": False,
            "response": "",
            "error": "All retry attempts failed",
            "model": model,
            "attempts": retries,
        }