from __future__ import annotations

import datetime as dt
import uuid

from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class ConvertHistory(Base):
    __tablename__ = "convert_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    file_id: Mapped[str] = mapped_column(String(64), index=True, default=lambda: uuid.uuid4().hex)
    file_name: Mapped[str] = mapped_column(String(255))
    file_format: Mapped[str] = mapped_column(String(10))
    file_size: Mapped[int] = mapped_column(Integer, default=0)

    upload_time: Mapped[dt.datetime] = mapped_column(DateTime, default=lambda: dt.datetime.utcnow())
    parse_time: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)
    convert_time: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)

    status: Mapped[str] = mapped_column(String(20), default="pending")  # pending/parsing/converting/success/fail/cancelled

    upload_file_path: Mapped[str | None] = mapped_column(String(255), nullable=True)
    parse_file_path: Mapped[str | None] = mapped_column(String(255), nullable=True)
    skill_file_path: Mapped[str | None] = mapped_column(String(255), nullable=True)
    download_url: Mapped[str | None] = mapped_column(String(255), nullable=True)

    user_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    error_msg: Mapped[str | None] = mapped_column(Text, nullable=True)

    # progress fields (0-100)
    parse_progress: Mapped[int] = mapped_column(Integer, default=0)
    convert_progress: Mapped[int] = mapped_column(Integer, default=0)

    # cancellation token (best-effort)
    cancel_token: Mapped[str] = mapped_column(String(64), default=lambda: uuid.uuid4().hex)


class DownloadToken(Base):
    __tablename__ = "download_token"

    token: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: uuid.uuid4().hex)
    skill_file_path: Mapped[str] = mapped_column(String(255))
    expires_at: Mapped[dt.datetime] = mapped_column(DateTime, index=True)

