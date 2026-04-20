"""Configuration loading helpers."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml

from raman_autofocus.schemas.config import AppConfig


def load_app_config(config_path: str | Path | None = None) -> AppConfig:
    """Load application config from YAML and optional environment overrides."""
    resolved_path = Path(config_path) if config_path else Path("config/defaults.yaml")
    raw_data: dict[str, Any] = {}

    if resolved_path.exists():
        with resolved_path.open("r", encoding="utf-8") as handle:
            loaded = yaml.safe_load(handle) or {}
            if not isinstance(loaded, dict):
                raise ValueError("Config root must be a mapping.")
            raw_data = loaded

    config = AppConfig.model_validate(raw_data)
    return _apply_environment_overrides(config)


def _apply_environment_overrides(config: AppConfig) -> AppConfig:
    """Apply lightweight environment overrides needed during local bootstrap."""
    host = os.getenv("RAMAN_AUTOFOCUS_HOST")
    port = os.getenv("RAMAN_AUTOFOCUS_PORT")

    update: dict[str, Any] = {}
    if host:
        update.setdefault("app", {})["host"] = host
    if port:
        update.setdefault("app", {})["port"] = int(port)

    if not update:
        return config
    return config.model_copy(update=update, deep=True)
