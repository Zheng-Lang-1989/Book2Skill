from __future__ import annotations

from pathlib import Path

from app.config import settings
from app.utils import ensure_dir, today_ymd


def base_data_dir() -> Path:
    p = settings.data_path()
    ensure_dir(p)
    return p


def upload_dir() -> Path:
    p = base_data_dir() / "upload" / today_ymd()
    ensure_dir(p)
    return p


def parse_dir() -> Path:
    p = base_data_dir() / "parse" / today_ymd()
    ensure_dir(p)
    return p


def skill_dir() -> Path:
    p = base_data_dir() / "skill" / today_ymd()
    ensure_dir(p)
    return p


def tmp_dir() -> Path:
    p = base_data_dir() / "tmp"
    ensure_dir(p)
    return p

