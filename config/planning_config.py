"""Loader for central planning configuration (config.json)."""
import hashlib
import json
from pathlib import Path
from typing import Any

from django.conf import settings


def load_planning_config(path: Path | None = None) -> dict[str, Any]:
    """Load the central planning configuration JSON file."""
    cfg_path = path or settings.PLANNING_CONFIG_PATH
    with open(cfg_path, "r", encoding="utf-8") as f:
        return json.load(f)


def get_config_hash(config: dict[str, Any] | None = None) -> str:
    """Return deterministic SHA-256 hex digest (first 16 chars) of config."""
    cfg = config if config is not None else load_planning_config()
    canonical = json.dumps(cfg, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()[:16]
