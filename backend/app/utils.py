from __future__ import annotations

import datetime as dt
import re
from pathlib import Path

from app.config import settings


SAFE_FILENAME_RE = re.compile(r"^[A-Za-z0-9\u4e00-\u9fff _().-]+$")


def utcnow() -> dt.datetime:
    # NOTE: SQLite often stores naive datetimes; keep everything UTC-naive to avoid
    # "can't compare offset-naive and offset-aware datetimes".
    return dt.datetime.utcnow()


def ensure_dir(p: Path) -> None:
    p.mkdir(parents=True, exist_ok=True)


def today_ymd() -> str:
    return utcnow().strftime("%Y%m%d")


def ext_lower(name: str) -> str:
    return Path(name).suffix.lower().lstrip(".")


def validate_filename(name: str) -> bool:
    return bool(SAFE_FILENAME_RE.match(name))


def strip_suffix(filename: str) -> str:
    p = Path(filename)
    return p.name[: -len(p.suffix)] if p.suffix else p.name


def resolve_safe_data_path(path_value: str | Path) -> Path:
    """Resolve path and enforce it stays under configured data directory."""
    candidate = Path(path_value).expanduser().resolve()
    data_root = settings.data_path()
    try:
        candidate.relative_to(data_root)
    except ValueError as exc:
        raise ValueError("illegal path outside data directory") from exc
    return candidate

