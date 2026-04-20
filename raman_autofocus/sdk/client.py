"""Lightweight HTTP client for future external integrations."""

from __future__ import annotations

from dataclasses import dataclass

import httpx


@dataclass(slots=True)
class RamanAutofocusClient:
    """Small helper around the REST API."""

    base_url: str = "http://127.0.0.1:8000"
    timeout_s: float = 10.0
    transport: httpx.BaseTransport | None = None

    def _client(self) -> httpx.Client:
        return httpx.Client(
            base_url=self.base_url,
            timeout=self.timeout_s,
            transport=self.transport,
        )

    def get_health(self) -> dict[str, object]:
        """Fetch service health."""
        with self._client() as client:
            response = client.get("/health")
            response.raise_for_status()
            return dict(response.json())

    def get_device_status(self) -> dict[str, object]:
        """Fetch current device status."""
        with self._client() as client:
            response = client.get("/devices/status")
            response.raise_for_status()
            return dict(response.json())

    def start_autofocus(self, payload: dict[str, object]) -> dict[str, object]:
        """Start an autofocus task."""
        with self._client() as client:
            response = client.post("/autofocus/start", json=payload)
            response.raise_for_status()
            return dict(response.json())

    def get_autofocus_status(self) -> dict[str, object]:
        """Fetch autofocus status."""
        with self._client() as client:
            response = client.get("/autofocus/status")
            response.raise_for_status()
            return dict(response.json())

    def stop_autofocus(self) -> dict[str, object]:
        """Request autofocus stop."""
        with self._client() as client:
            response = client.post("/autofocus/stop")
            response.raise_for_status()
            return dict(response.json())

    def get_autofocus_result(self) -> dict[str, object]:
        """Fetch the latest autofocus result."""
        with self._client() as client:
            response = client.get("/autofocus/result")
            response.raise_for_status()
            return dict(response.json())

    def get_autofocus_history(self) -> dict[str, object]:
        """Fetch autofocus run history."""
        with self._client() as client:
            response = client.get("/autofocus/history")
            response.raise_for_status()
            return dict(response.json())

    def get_config(self) -> dict[str, object]:
        """Fetch runtime config."""
        with self._client() as client:
            response = client.get("/config")
            response.raise_for_status()
            return dict(response.json())
