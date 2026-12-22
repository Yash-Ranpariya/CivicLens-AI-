"""Shared utilities and constants for CivicLens AI dataset pipeline."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
CUSTOM_DIR = DATA_DIR / "custom"
SYNTHETIC_DIR = DATA_DIR / "synthetic"
METADATA_DIR = DATA_DIR / "metadata"

SOURCES_FILE = METADATA_DIR / "dataset_sources.json"
DOWNLOAD_LOG_FILE = METADATA_DIR / "download_log.json"
STATS_FILE = METADATA_DIR / "dataset_stats.json"
VALIDATION_FILE = METADATA_DIR / "validation_report.json"

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO-8601 format."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def read_json(path: Path, default: Any = None) -> Any:
    """Load JSON file if present, otherwise return default."""
    if not path.exists():
        return default
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def write_json(path: Path, payload: Any) -> None:
    """Write JSON atomically with UTF-8 encoding."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    with tmp_path.open("w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
    tmp_path.replace(path)


def file_hash(path: Path, algorithm: str = "md5", chunk_size: int = 1024 * 1024) -> str:
    """Compute hex digest of a file in streaming fashion."""
    h = hashlib.new(algorithm)
    with path.open("rb") as f:
        while True:
            chunk = f.read(chunk_size)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def load_sources() -> dict[str, Any]:
    """Load dataset_sources.json metadata."""
    data = read_json(SOURCES_FILE, {})
    return data.get("datasets", {})


def format_bytes(num_bytes: int | float | None) -> str:
    """Format byte count into human-readable units."""
    if num_bytes is None:
        return "unknown"
    size = float(num_bytes)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size < 1024.0 or unit == "TB":
            return f"{size:.2f} {unit}"
        size /= 1024.0
    return f"{size:.2f} TB"


def dir_size_bytes(path: Path) -> int:
    """Return total byte size of all files under a directory."""
    if not path.exists():
        return 0
    return sum(p.stat().st_size for p in path.rglob("*") if p.is_file())
