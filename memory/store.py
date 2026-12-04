"""Safe, atomic JSON persistence helpers for local user profile storage."""

from __future__ import annotations

import json
import logging
import os
import shutil
import tempfile
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


def _backup_file(source: Path, destination: Path) -> None:
    """Copy *source* to *destination*, logging instead of raising on failure."""
    try:
        shutil.copy2(source, destination)
    except OSError as exc:
        logger.warning("Could not write backup %s: %s", destination, exc)


def _read_json_dict(path: Path) -> dict[str, Any]:
    """Read a JSON file as UTF-8 and ensure the top-level value is a dict."""
    with path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"Expected JSON object in {path}, got {type(data).__name__}")
    return data


def load_json_safe(
    path: str | Path,
    default_factory: Callable[[], dict[str, Any]],
) -> dict[str, Any]:
    """Load a JSON object from *path*, recovering from backup or defaults on corruption.

    If *path* is unreadable or invalid JSON, a timestamped ``.corrupt.*.bak`` copy is
    preserved before attempting to recover from ``<filename>.bak`` or returning a fresh
    object from *default_factory*.
    """
    target = Path(path)
    if not target.exists():
        return default_factory()

    try:
        return _read_json_dict(target)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        logger.warning("Failed to load JSON from %s (%s). Attempting recovery.", target, exc)
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        corrupt_backup = target.with_name(f"{target.stem}.corrupt.{timestamp}{target.suffix}.bak")
        _backup_file(target, corrupt_backup)

        rolling_backup = target.with_name(f"{target.name}.bak")
        if rolling_backup.exists():
            try:
                recovered = _read_json_dict(rolling_backup)
                logger.info("Recovered JSON state from backup %s.", rolling_backup)
                return recovered
            except (OSError, json.JSONDecodeError, ValueError) as backup_exc:
                logger.warning("Backup %s is also unreadable (%s).", rolling_backup, backup_exc)

        return default_factory()


def save_json_atomic(
    path: str | Path,
    data: dict[str, Any],
    create_backup: bool = True,
) -> Path:
    """Atomically write *data* as UTF-8 JSON to *path*.

    Creates parent directories when needed (safely handling bare filenames with no
    directory component), optionally updates a ``.bak`` copy of the previous valid file,
    flushes to disk, and replaces the target via ``os.replace``.
    """
    target = Path(path)
    parent = target.parent
    target_dir = parent if str(parent) not in ("", ".") else Path(".")
    if str(parent) not in ("", "."):
        parent.mkdir(parents=True, exist_ok=True)

    if create_backup and target.exists():
        try:
            _read_json_dict(target)
            _backup_file(target, target.with_name(f"{target.name}.bak"))
        except (OSError, json.JSONDecodeError, ValueError):
            # Avoid overwriting a known-good backup with a broken file.
            pass

    fd, tmp_name = tempfile.mkstemp(prefix=f".{target.stem}_", suffix=".tmp", dir=target_dir)
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path, target)
    except Exception:
        if tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass
        raise

    return target
