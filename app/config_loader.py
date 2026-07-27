"""Loads and validates the gateway's JSON config file into GatewayConfig."""

import json
from pathlib import Path

from .models import GatewayConfig


def load_config(path: str | Path) -> GatewayConfig:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")

    with path.open("r", encoding="utf-8") as f:
        raw = json.load(f)

    return GatewayConfig.model_validate(raw)
