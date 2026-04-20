"""Service-layer wrapper for running autofocus jobs."""

from __future__ import annotations

import asyncio
import uuid
from collections import deque
from typing import Awaitable, Callable

from raman_autofocus.core.autofocus import AutofocusEngine
from raman_autofocus.schemas.autofocus import AutofocusResult, AutofocusRunConfig
from raman_autofocus.schemas.api import AutofocusStatusResponse, AutofocusTaskResponse
from raman_autofocus.services.device_manager import DeviceManager
from raman_autofocus.storage.filesystem import FileSystemRunStorage

EventCallback = Callable[[dict[str, object]], Awaitable[None]]


class AutofocusService:
    """Owns one cooperative autofocus task and its latest result."""

    def __init__(
        self,
        device_manager: DeviceManager,
        event_callback: EventCallback | None = None,
    ) -> None:
        self.device_manager = device_manager
        self.event_callback = event_callback
        self._stop_event = asyncio.Event()
        self._latest_result: AutofocusResult | None = None
        self._history: deque[AutofocusResult] = deque(maxlen=20)
        self._task: asyncio.Task[None] | None = None
        self._task_id: str | None = None
        self._state = "idle"
        self._latest_event: str | None = None
        self._error: str | None = None
        self._progress = 0.0

    @property
    def latest_result(self) -> AutofocusResult | None:
        """Return the most recent autofocus result."""
        return self._latest_result

    async def run(self, config: AutofocusRunConfig) -> AutofocusResult:
        """Execute autofocus synchronously using the current devices."""
        self._stop_event = asyncio.Event()
        engine = AutofocusEngine(
            stage=self.device_manager.stage,
            raman=self.device_manager.raman,
            storage=FileSystemRunStorage(config.storage.base_dir),
            progress_callback=self._handle_engine_event,
        )
        self._latest_result = await engine.run(config, stop_event=self._stop_event)
        return self._latest_result

    async def start(self, config: AutofocusRunConfig) -> AutofocusTaskResponse:
        """Start an autofocus task in the background."""
        if self._task is not None and not self._task.done():
            return AutofocusTaskResponse(
                task_id=self._task_id,
                state="running",
                message="Autofocus task is already running.",
            )

        self._stop_event = asyncio.Event()
        self._task_id = uuid.uuid4().hex[:12]
        self._state = "running"
        self._latest_event = "autofocus.started"
        self._error = None
        self._progress = 0.0
        self._task = asyncio.create_task(self._run_task(config))
        await self._emit_event(
            {
                "event": "autofocus.started",
                "task_id": self._task_id,
                "mode": config.mode,
            }
        )
        return AutofocusTaskResponse(task_id=self._task_id, state="running")

    def get_status(self) -> AutofocusStatusResponse:
        """Return current autofocus task status."""
        return AutofocusStatusResponse(
            task_id=self._task_id,
            state=self._state,  # type: ignore[arg-type]
            run_id=self._latest_result.run_id if self._latest_result is not None else None,
            latest_event=self._latest_event,
            progress=self._progress,
            error=self._error,
        )

    def get_history(self) -> list[AutofocusResult]:
        """Return recent autofocus results."""
        return list(self._history)

    def request_stop(self) -> None:
        """Request a cooperative stop for the current autofocus job."""
        self._stop_event.set()

    async def _run_task(self, config: AutofocusRunConfig) -> None:
        try:
            result = await self.run(config)
            self._latest_result = result
            self._history.appendleft(result)
            self._state = result.status
            self._latest_event = f"autofocus.{result.status}"
            self._progress = 1.0 if result.status == "completed" else self._progress
            await self._emit_event(
                {
                    "event": self._latest_event,
                    "task_id": self._task_id,
                    "run_id": result.run_id,
                    "best_z": result.best_z,
                    "status": result.status,
                }
            )
        except Exception as exc:
            self._state = "failed"
            self._error = str(exc)
            self._latest_event = "autofocus.failed"
            await self._emit_event(
                {
                    "event": "autofocus.failed",
                    "task_id": self._task_id,
                    "error": str(exc),
                }
            )

    async def _handle_engine_event(self, payload: dict[str, object]) -> None:
        self._latest_event = str(payload.get("event"))
        completed_points = int(payload.get("completed_points", 0))
        self._progress = min(0.99, completed_points / max(completed_points + 1, 1))
        event_payload = dict(payload)
        event_payload["task_id"] = self._task_id
        await self._emit_event(event_payload)

    async def _emit_event(self, payload: dict[str, object]) -> None:
        if self.event_callback is not None:
            await self.event_callback(payload)
