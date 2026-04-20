"""Lightweight HTTP client for future external integrations."""

from __future__ import annotations

from dataclasses import dataclass

import httpx


@dataclass(slots=True)
class RamanAutofocusClient:
    """Small helper around the REST API."""

    base_url: str = "http://127.0.0.1:8000"
    timeout_s: float = 10.0

    def get_health(self) -> dict[str, object]:
        """Fetch service health."""
        with httpx.Client(base_url=self.base_url, timeout=self.timeout_s) as client:
            response = client.get("/health")
            response.raise_for_status()
            return dict(response.json())

    def get_device_status(self) -> dict[str, object]:
        """Fetch current device status."""
        with httpx.Client(base_url=self.base_url, timeout=self.timeout_s) as client:
            response = client.get("/devices/status")
            response.raise_for_status()
            return dict(response.json())
