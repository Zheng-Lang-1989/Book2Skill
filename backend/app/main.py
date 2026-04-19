from __future__ import annotations

import asyncio
import datetime as dt
import io
import logging
import os
import re
import secrets
import time
import uuid
import zipfile
from pathlib import Path

from fastapi import BackgroundTasks, Depends, FastAPI, File, HTTPException, Query, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db import engine, get_session
from app.models import Base, ConvertHistory, DownloadToken
from app.parser import parse_to_markdown
from app.schemas import (
    ApiResponse,
    BatchConvertRequest,
    ConvertRequest,
    ParseRequest,
)
from app.skill_converter import convert_markdown_to_skill_bundle_async
from app.storage import parse_dir, skill_dir, upload_dir
from app.utils import ensure_dir, ext_lower, resolve_safe_data_path, strip_suffix, utcnow, validate_filename


logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger("book2skill.api")

app = FastAPI(title="Book2Skill API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_allow_origins,
    allow_credentials=settings.cors_allow_credentials,
    allow_methods=settings.cors_allow_methods,
    allow_headers=settings.cors_allow_headers,
)


@app.on_event("startup")
async def _startup() -> None:
    ensure_dir(settings.data_path())
    logger.info("starting service env=%s data_dir=%s", settings.app_env, settings.data_path())
    # create tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # best-effort daily cleanup for old history (retention from settings)
    asyncio.create_task(_daily_cleanup())


@app.exception_handler(HTTPException)
async def _http_exception_handler(_req: Request, exc: HTTPException) -> JSONResponse:
    if isinstance(exc.detail, dict) and {"code", "message", "data"} <= set(exc.detail.keys()):
        return JSONResponse(status_code=exc.status_code, content=exc.detail)
    return JSONResponse(status_code=exc.status_code, content={"code": exc.status_code, "message": str(exc.detail), "data": None})


@app.exception_handler(Exception)
async def _unhandled_exception_handler(_req: Request, exc: Exception) -> JSONResponse:
    logger.exception("unhandled exception: %s", exc)
    detail = f"服务器错误：{exc}" if settings.app_debug else "服务器内部错误，请稍后重试"
    return JSONResponse(status_code=500, content={"code": 500, "message": detail, "data": None})


def ok(data: dict | list | str | None = None, message: str = "成功") -> ApiResponse:
    return ApiResponse(code=200, message=message, data=data)


def fail(code: int, message: str) -> HTTPException:
    return HTTPException(status_code=code, detail={"code": code, "message": message, "data": None})


def _error_text(exc: Exception, *, fallback: str) -> str:
    msg = str(exc).strip()
    if msg:
        # Keep exception class for opaque short messages (e.g. KeyError: '"name"').
        if len(msg) <= 20:
            return f"{exc.__class__.__name__}: {msg}"
        return msg
    return f"{fallback}（{exc.__class__.__name__}）"


def _classify_error(error_msg: str | None) -> dict[str, str]:
    msg = (error_msg or "").strip()
    msg_lower = msg.lower()
    if not msg:
        return {"error_category": "", "retry_advice": ""}

    user_fixable_keywords = [
        "解析后的Markdown为空",
        "PDF未提取到可用文本",
        "章节模块",
        "核心知识点必须",
        "加载的前提条件必须",
        "关键内容",
        "Skill正文缺少必要章节",
        "Skill正文为空",
        "文件不存在",
        "不支持该文件格式",
        "文件过大",
        "非法文件路径",
    ]
    system_keywords = [
        "LLM请求失败",
        "LLM响应格式异常",
        "LLM返回内容为空",
        "KeyError",
        "TypeError",
        "ValueError",
        "HTTP ",
        "timeout",
        "timed out",
        "连接",
        "网络",
        "未知异常",
    ]

    if any(k.lower() in msg_lower for k in user_fixable_keywords):
        return {
            "error_category": "user_fixable",
            "retry_advice": "请先修正文档内容或格式（例如保证文本可提取、结构完整）后再重试转换。",
        }
    if any(k.lower() in msg_lower for k in system_keywords):
        return {
            "error_category": "system",
            "retry_advice": "系统处理异常，建议稍后重试；若持续失败，请检查LLM配置、网络连通性与服务日志。",
        }
    return {
        "error_category": "system",
        "retry_advice": "出现未归类的系统错误，建议稍后重试；若重复出现，请联系管理员排查。",
    }


def _safe_file_path_or_fail(path: str | None, *, missing_message: str = "文件不存在") -> Path:
    if not path:
        raise fail(400, "缺少参数")
    try:
        p = resolve_safe_data_path(path)
    except ValueError:
        raise fail(400, "非法文件路径")
    if not p.exists() or not p.is_file():
        raise fail(404, missing_message)
    return p


def _public_download_url(token: str) -> str:
    # front-end can call /api/v1/download?token=...
    return f"/api/v1/download?token={token}"


def _collect_bundle_members(root_skill_file: Path) -> list[Path]:
    """
    Collect files for single-convert download bundle:
    - root skill file itself
    - all generated chapter reference files in the same directory
    """
    members: list[Path] = [root_skill_file]
    for fp in sorted(root_skill_file.parent.glob("chapter_*.md")):
        if fp.is_file():
            members.append(fp)
    return members


def _latin1_safe_filename(name: str, fallback: str) -> str:
    """
    Starlette response headers are encoded as latin-1.
    If filename contains non-latin-1 chars (e.g. Chinese), degrade to ASCII-safe name.
    """
    candidate = (name or "").strip().replace("\\", "_").replace("/", "_") or fallback
    try:
        candidate.encode("latin-1")
        return candidate
    except UnicodeEncodeError:
        safe = re.sub(r"[^A-Za-z0-9._-]+", "_", candidate).strip("._")
        if not safe:
            safe = fallback
        if "." not in safe and "." in fallback:
            safe = f"{safe}.{fallback.rsplit('.', 1)[1]}"
        return safe[:120]


async def _issue_download_token(session: AsyncSession, skill_file_path: str) -> str:
    token = uuid.uuid4().hex
    expires_at = utcnow() + dt.timedelta(hours=max(1, settings.download_token_ttl_hours))
    session.add(DownloadToken(token=token, skill_file_path=skill_file_path, expires_at=expires_at))
    await session.commit()
    return _public_download_url(token)


@app.middleware("http")
async def _request_guard_and_log(request: Request, call_next):
    started_at = time.perf_counter()
    req_id = uuid.uuid4().hex[:12]
    response: JSONResponse | FileResponse | StreamingResponse
    if settings.api_key.strip() and request.url.path.startswith("/api/"):
        api_key = request.headers.get("x-api-key", "")
        if not api_key or not secrets.compare_digest(api_key, settings.api_key.strip()):
            response = JSONResponse(status_code=401, content={"code": 401, "message": "未授权访问", "data": None})
            response.headers["X-Request-ID"] = req_id
            return response
    response = await call_next(request)
    elapsed_ms = (time.perf_counter() - started_at) * 1000
    response.headers["X-Request-ID"] = req_id
    logger.info("%s %s status=%s latency_ms=%.2f", request.method, request.url.path, response.status_code, elapsed_ms)
    return response


@app.get("/api/v1/healthz", response_model=ApiResponse)
async def healthz(session: AsyncSession = Depends(get_session)):
    await session.execute(select(1))
    return ok({"status": "ok", "env": settings.app_env, "time": utcnow().isoformat()})


@app.post("/api/v1/upload", response_model=ApiResponse)
async def upload(files: list[UploadFile] = File(...), user_id: str | None = None, session: AsyncSession = Depends(get_session)):
    if not files:
        raise fail(400, "未找到上传文件")
    if len(files) > settings.max_files_per_batch:
        raise fail(400, f"单次最多上传{settings.max_files_per_batch}个文件")

    out: list[dict] = []
    for f in files:
        if not f.filename:
            raise fail(400, "文件名为空")
        if not validate_filename(f.filename):
            raise fail(400, "文件名包含特殊字符，禁止上传")
        fmt = ext_lower(f.filename)
        if fmt not in {"pdf", "epub"}:
            raise fail(400, "不支持该文件格式，请上传PDF或EPUB格式")

        # read to disk while counting size
        max_bytes = settings.max_file_mb * 1024 * 1024
        uid = uuid.uuid4().hex
        ts = int(time.time())
        saved_name = f"{strip_suffix(f.filename)}_{ts}.{fmt}"
        dst = upload_dir() / saved_name

        size = 0
        ensure_dir(dst.parent)
        with open(dst, "wb") as w:
            while True:
                chunk = await f.read(1024 * 1024)
                if not chunk:
                    break
                size += len(chunk)
                if size > max_bytes:
                    try:
                        w.close()
                        os.remove(dst)
                    except Exception:
                        pass
                    raise fail(400, f"文件过大，单个文件最大支持{settings.max_file_mb}MB")
                w.write(chunk)

        rec = ConvertHistory(
            file_id=uid,
            file_name=f.filename,
            file_format=fmt,
            file_size=size,
            user_id=user_id,
            status="pending",
        )
        rec.upload_file_path = str(dst)
        session.add(rec)
        await session.commit()

        out.append(
            {
                "file_id": uid,
                "file_name": f.filename,
                "file_size": size,
                "file_format": fmt,
                "upload_time": rec.upload_time.isoformat(),
            }
        )

    return ok(out)


@app.post("/api/v1/parse", response_model=ApiResponse)
async def parse(req: ParseRequest, background: BackgroundTasks, session: AsyncSession = Depends(get_session)):
    rec = await session.scalar(select(ConvertHistory).where(ConvertHistory.file_id == req.file_id))
    if not rec:
        raise fail(404, "文件不存在")

    upload_path = _safe_file_path_or_fail(rec.upload_file_path, missing_message="文件不存在")

    if rec.status in {"parsing", "converting"}:
        return ok({"file_id": rec.file_id, "progress": rec.parse_progress, "status": rec.status, "parse_file_path": rec.parse_file_path})

    rec.status = "parsing"
    rec.parse_progress = 0
    rec.cancel_token = uuid.uuid4().hex
    rec.error_msg = None
    await session.commit()

    background.add_task(_do_parse, rec.file_id, str(upload_path))
    return ok({"file_id": rec.file_id, "progress": 0, "status": "parsing"})


async def _do_parse(file_id: str, upload_path: str) -> None:
    from app.db import SessionLocal

    async with SessionLocal() as session:
        rec = await session.scalar(select(ConvertHistory).where(ConvertHistory.file_id == file_id))
        if not rec:
            return
        token = rec.cancel_token
        try:
            for p in (5, 15, 35):
                if await _is_cancelled(session, file_id, token):
                    return
                rec.parse_progress = p
                await session.commit()
                await asyncio.sleep(0.05)

            md = parse_to_markdown(Path(upload_path))
            if not (md or "").strip():
                raise ValueError("解析后的Markdown为空（可能为扫描件/图片型文件或解析失败）")
            if await _is_cancelled(session, file_id, token):
                return
            rec.parse_progress = 80
            await session.commit()

            dst = parse_dir() / f"{file_id}_parse.md"
            ensure_dir(dst.parent)
            dst.write_text(md, encoding="utf-8")

            rec.parse_file_path = str(dst)
            rec.parse_time = utcnow()
            rec.parse_progress = 100
            rec.status = "pending"
            await session.commit()
        except Exception as e:
            logger.exception("parse failed file_id=%s", file_id)
            rec.status = "fail"
            rec.error_msg = f"解析失败：{_error_text(e, fallback='解析过程发生未知异常')}"
            await session.commit()


@app.post("/api/v1/convert", response_model=ApiResponse)
async def convert(req: ConvertRequest, background: BackgroundTasks, session: AsyncSession = Depends(get_session)):
    rec = await session.scalar(select(ConvertHistory).where(ConvertHistory.file_id == req.file_id))
    if not rec:
        raise fail(404, "文件不存在")

    if not rec.parse_file_path:
        raise fail(400, "请先完成解析")
    parse_path = _safe_file_path_or_fail(rec.parse_file_path, missing_message="解析文件不存在")
    if Path(req.parse_file_path).expanduser().resolve() != parse_path:
        raise fail(400, "解析文件路径与记录不一致")

    # basic rate limit per user (best-effort)
    if req.user_id:
        since = utcnow() - dt.timedelta(minutes=1)
        cnt = await session.scalar(
            select(func.count()).select_from(ConvertHistory).where(ConvertHistory.user_id == req.user_id, ConvertHistory.convert_time >= since)
        )
        if cnt and cnt >= settings.user_convert_per_minute:
            raise fail(429, "请求过于频繁，请稍后再试")

    if rec.status == "converting":
        return ok({"file_id": rec.file_id, "progress": rec.convert_progress, "status": rec.status, "download_url": rec.download_url})

    rec.status = "converting"
    rec.convert_progress = 0
    rec.cancel_token = uuid.uuid4().hex
    rec.error_msg = None
    await session.commit()

    background.add_task(_do_convert, rec.file_id, str(parse_path), req.custom_params or {})
    return ok({"file_id": rec.file_id, "progress": 0, "status": "converting"})


async def _do_convert(file_id: str, parse_path: str, custom_params: dict) -> None:
    from app.db import SessionLocal

    async with SessionLocal() as session:
        rec = await session.scalar(select(ConvertHistory).where(ConvertHistory.file_id == file_id))
        if not rec:
            return
        token = rec.cancel_token
        try:
            for p in (10, 25, 45):
                if await _is_cancelled(session, file_id, token):
                    return
                rec.convert_progress = p
                await session.commit()
                await asyncio.sleep(0.05)

            md = Path(parse_path).read_text(encoding="utf-8", errors="ignore")
            if await _is_cancelled(session, file_id, token):
                return
            rec.convert_progress = 70
            await session.commit()

            async def _report(pct: int) -> None:
                if await _is_cancelled(session, file_id, token):
                    return
                rec.convert_progress = int(max(0, min(99, pct)))
                await session.commit()

            root_md, modules = await convert_markdown_to_skill_bundle_async(md, rec.file_name, custom_params, progress_reporter=_report)
            if await _is_cancelled(session, file_id, token):
                return

            out_dir = skill_dir() / file_id
            ensure_dir(out_dir)

            root_path = out_dir / "SKILL.md"
            root_path.write_text(root_md, encoding="utf-8")
            for fn, content in modules.items():
                (out_dir / fn).write_text(content, encoding="utf-8")

            rec.skill_file_path = str(root_path)
            rec.convert_time = utcnow()
            rec.convert_progress = 100
            rec.status = "success"
            # tokenized url
            dl = await _issue_download_token(session, str(root_path))
            rec.download_url = dl
            await session.commit()
        except Exception as e:
            logger.exception("convert failed file_id=%s", file_id)
            rec.status = "fail"
            rec.error_msg = f"转换失败，请重试：{_error_text(e, fallback='转换过程发生未知异常')}"
            await session.commit()


@app.post("/api/v1/cancel", response_model=ApiResponse)
async def cancel(file_id: str, session: AsyncSession = Depends(get_session)):
    rec = await session.scalar(select(ConvertHistory).where(ConvertHistory.file_id == file_id))
    if not rec:
        raise fail(404, "文件不存在")
    rec.status = "cancelled"
    rec.error_msg = "已取消"
    await session.commit()
    return ok({"file_id": file_id, "status": "cancelled"})


@app.get("/api/v1/progress", response_model=ApiResponse)
async def progress(file_id: str, session: AsyncSession = Depends(get_session)):
    rec = await session.scalar(select(ConvertHistory).where(ConvertHistory.file_id == file_id))
    if not rec:
        raise fail(404, "文件不存在")
    err_ctx = _classify_error(rec.error_msg)
    return ok(
        {
            "file_id": rec.file_id,
            "status": rec.status,
            "parse_progress": rec.parse_progress,
            "convert_progress": rec.convert_progress,
            "parse_file_path": rec.parse_file_path,
            "skill_file_path": rec.skill_file_path,
            "download_url": rec.download_url,
            "error_msg": rec.error_msg,
            "error_category": err_ctx["error_category"],
            "retry_advice": err_ctx["retry_advice"],
        }
    )


async def _is_cancelled(session: AsyncSession, file_id: str, token: str) -> bool:
    rec = await session.scalar(select(ConvertHistory).where(ConvertHistory.file_id == file_id))
    if not rec:
        return True
    if rec.cancel_token != token:
        return True
    if rec.status == "cancelled":
        return True
    return False


@app.get("/api/v1/history", response_model=ApiResponse)
async def history(
    user_id: str | None = None,
    status: str | None = Query(default=None, description="success/fail/pending/parsing/converting"),
    format: str | None = Query(default=None, description="pdf/epub"),
    keyword: str | None = None,
    page: int = 1,
    page_size: int = 10,
    session: AsyncSession = Depends(get_session),
):
    q = select(ConvertHistory)
    if user_id:
        q = q.where(ConvertHistory.user_id == user_id)
    if status:
        q = q.where(ConvertHistory.status == status)
    if format:
        q = q.where(ConvertHistory.file_format == format.lower())
    if keyword:
        escaped = keyword.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        q = q.where(ConvertHistory.file_name.like(f"%{escaped}%", escape="\\"))

    total = await session.scalar(select(func.count()).select_from(q.subquery()))
    q = q.order_by(ConvertHistory.upload_time.desc()).offset((page - 1) * page_size).limit(page_size)
    rows = (await session.execute(q)).scalars().all()

    data = {
        "total": int(total or 0),
        "page": page,
        "page_size": page_size,
        "records": [
            {
                "file_id": r.file_id,
                "file_name": r.file_name,
                "file_format": r.file_format,
                "file_size": r.file_size,
                "upload_time": r.upload_time.isoformat(),
                "parse_time": r.parse_time.isoformat() if r.parse_time else None,
                "convert_time": r.convert_time.isoformat() if r.convert_time else None,
                "status": r.status,
                "parse_progress": r.parse_progress,
                "convert_progress": r.convert_progress,
                "parse_file_path": r.parse_file_path,
                "skill_file_path": r.skill_file_path,
                "download_url": r.download_url,
                "error_msg": r.error_msg,
                "error_category": _classify_error(r.error_msg)["error_category"],
                "retry_advice": _classify_error(r.error_msg)["retry_advice"],
            }
            for r in rows
        ],
    }
    return ok(data)


@app.get("/api/v1/download")
async def download(token: str | None = None, skill_file_path: str | None = None, session: AsyncSession = Depends(get_session)):
    # PRD specifies skill_file_path query. Prefer token (safer) but keep compatibility.
    path: str | None = None
    if token:
        t = await session.scalar(select(DownloadToken).where(DownloadToken.token == token))
        if not t:
            raise fail(404, "下载链接无效或已过期")
        if t.expires_at < utcnow():
            await session.execute(delete(DownloadToken).where(DownloadToken.token == token))
            await session.commit()
            raise fail(404, "下载链接无效或已过期")
        path = t.skill_file_path
    elif settings.allow_legacy_path_download:
        path = skill_file_path
    else:
        raise fail(400, "请使用下载令牌")

    p = _safe_file_path_or_fail(path, missing_message="文件不存在")

    # Prefer returning a conversion bundle (root + chapters) when available.
    if p.suffix.lower() == ".md" and p.name == "SKILL.md":
        bundle_members = _collect_bundle_members(p)
        # If chapter refs exist, return zip bundle; else keep legacy single-file behavior.
        if len(bundle_members) > 1:
            mem = io.BytesIO()
            with zipfile.ZipFile(mem, mode="w", compression=zipfile.ZIP_DEFLATED) as z:
                for fp in bundle_members:
                    z.write(fp, arcname=fp.name)
            mem.seek(0)
            zip_name = _latin1_safe_filename(f"{strip_suffix(p.name)}_bundle.zip", "skill_bundle.zip")
            return StreamingResponse(
                mem,
                media_type="application/zip",
                headers={"Content-Disposition": f"attachment; filename={zip_name}"},
            )

    safe_name = _latin1_safe_filename(p.name, "SKILL.md")
    return FileResponse(path=p, media_type="text/markdown; charset=utf-8", filename=safe_name)


@app.post("/api/v1/batch/convert", response_model=ApiResponse)
async def batch_convert(req: BatchConvertRequest, background: BackgroundTasks, session: AsyncSession = Depends(get_session)):
    if not req.file_ids:
        raise fail(400, "file_ids为空")
    if len(req.file_ids) > settings.max_files_per_batch:
        raise fail(400, f"单次最多转换{settings.max_files_per_batch}个文件")

    # start conversions for any with parse_file_path present
    rows = (await session.execute(select(ConvertHistory).where(ConvertHistory.file_id.in_(req.file_ids)))).scalars().all()
    found = {r.file_id: r for r in rows}
    missing = [fid for fid in req.file_ids if fid not in found]
    if missing:
        raise fail(404, f"部分文件不存在：{', '.join(missing)}")

    for r in rows:
        if r.parse_file_path and r.status not in {"converting", "success"}:
            r.status = "converting"
            r.convert_progress = 0
    await session.commit()

    for r in rows:
        if r.parse_file_path and r.status == "converting":
            background.add_task(_do_convert, r.file_id, r.parse_file_path, {})

    return ok(
        {
            "total": len(req.file_ids),
            "items": [
                {"file_id": r.file_id, "status": r.status, "progress": r.convert_progress, "error_msg": r.error_msg} for r in rows
            ],
        }
    )


@app.get("/api/v1/batch/download")
async def batch_download(skill_file_paths: list[str] = Query(default_factory=list)):
    paths = [p for p in (skill_file_paths or []) if p]
    if not paths:
        raise fail(400, "skill_file_paths为空")
    mem = io.BytesIO()
    with zipfile.ZipFile(mem, mode="w", compression=zipfile.ZIP_DEFLATED) as z:
        for p in paths:
            try:
                fp = _safe_file_path_or_fail(p)
            except HTTPException:
                continue
            z.write(fp, arcname=fp.name)
    mem.seek(0)
    return StreamingResponse(
        mem,
        media_type="application/zip",
        headers={"Content-Disposition": "attachment; filename=skills.zip"},
    )


@app.delete("/api/v1/history/{file_id}", response_model=ApiResponse)
async def delete_history(file_id: str, session: AsyncSession = Depends(get_session)):
    await session.execute(delete(ConvertHistory).where(ConvertHistory.file_id == file_id))
    await session.commit()
    return ok({"file_id": file_id})


@app.post("/api/v1/history/cleanup", response_model=ApiResponse)
async def cleanup_history(days: int = 30, session: AsyncSession = Depends(get_session)):
    if days < 1 or days > 3650:
        raise fail(400, "days参数范围应在1~3650之间")
    cutoff = utcnow() - dt.timedelta(days=days)
    await session.execute(delete(ConvertHistory).where(ConvertHistory.upload_time < cutoff))
    await session.commit()
    return ok({"retained_days": days})


async def _daily_cleanup() -> None:
    # keep it simple: delete old db records daily; file cleanup can be added later
    from app.db import SessionLocal

    while True:
        try:
            async with SessionLocal() as session:
                cutoff = utcnow() - dt.timedelta(days=max(1, settings.cleanup_retention_days))
                await session.execute(delete(ConvertHistory).where(ConvertHistory.upload_time < cutoff))
                await session.commit()
        except Exception as exc:
            logger.exception("daily cleanup failed: %s", exc)
        await asyncio.sleep(24 * 60 * 60)

