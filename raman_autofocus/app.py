"""FastAPI application factory."""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from raman_autofocus.api.routes import router
from raman_autofocus.api.websocket_manager import WebSocketManager
from raman_autofocus.core.config_loader import load_app_config
from raman_autofocus.services.autofocus_service import AutofocusService
from raman_autofocus.services.device_manager import DeviceManager


def create_app() -> FastAPI:
    """Create the FastAPI application with stage-1 dependencies wired."""
    config = load_app_config()
    device_manager = DeviceManager.from_config(config)
    websocket_manager = WebSocketManager()
    autofocus_service = AutofocusService(
        device_manager=device_manager,
        event_callback=websocket_manager.broadcast,
    )

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        await device_manager.connect_all()
        try:
            yield
        finally:
            await device_manager.disconnect_all()

    app = FastAPI(
        title=config.app.name,
        version="0.1.0",
        description="Raman autofocus backend scaffold.",
        lifespan=lifespan,
    )
    app.state.config = config
    app.state.device_manager = device_manager
    app.state.websocket_manager = websocket_manager
    app.state.autofocus_service = autofocus_service
    app.include_router(router)

    return app
