from __future__ import annotations

from pathlib import Path


def parse_to_markdown(source_path: Path) -> str:
    """
    Best-effort document parsing into plain Markdown.
    PRD mentions opendataloader; we try it first, then fall back to local libs.
    """
    # Prefer opendataloader (as PRD suggests). Only fall back when:
    # - opendataloader is not installed, or
    # - all compatible APIs fail, or
    # - it returns empty text (then we try local extractors as best-effort).
    od_err: Exception | None = None
    try:
        # opendataloader API may differ by version; probe multiple entrypoints.
        from opendataloader import OpenDataLoader  # type: ignore

        loader = OpenDataLoader()
        candidate_calls = []
        for name in ("load", "load_data", "load_file"):
            fn = getattr(loader, name, None)
            if callable(fn):
                candidate_calls.append((name, fn))

        docs = None
        last_call_err: Exception | None = None
        for name, fn in candidate_calls:
            try:
                docs = fn(str(source_path))
                break
            except Exception as e:
                last_call_err = e
                continue

        if docs is None:
            if last_call_err is not None:
                raise last_call_err
            raise RuntimeError("opendataloader未提供可用的load接口（load/load_data/load_file均不可用）")

        # normalize docs into iterable
        if isinstance(docs, dict):
            docs_iter = docs.values()
        else:
            docs_iter = docs

        parts: list[str] = []
        try:
            for d in docs_iter:
                if d is None:
                    continue
                # common shapes: langchain Document(page_content), custom .text, or plain str
                text = getattr(d, "page_content", None) or getattr(d, "text", None)
                if text is None and isinstance(d, dict):
                    text = d.get("page_content") or d.get("text") or d.get("content")
                if text is None:
                    text = str(d)
                text = (text or "").strip()
                if text and text.lower() not in {"none", "null"}:
                    parts.append(text)
        except Exception as e:
            raise RuntimeError(f"opendataloader返回结果解析失败：{e}") from e

        md = "\n\n".join(parts).strip()
        if md:
            return md
    except ModuleNotFoundError as e:
        # PRD 提及的 opendataloader 在多数环境未安装；PyPI 也无同名稳定包，避免误导性双重报错。
        od_err = None if getattr(e, "name", None) == "opendataloader" else e
    except Exception as e:
        od_err = e

    suffix = source_path.suffix.lower()
    if suffix == ".pdf":
        try:
            return _parse_pdf_pymupdf(source_path)
        except Exception as e:
            # If opendataloader was attempted and failed, surface that too.
            if od_err is not None:
                raise ValueError(f"PDF解析失败（opendataloader优先失败：{od_err}；本地解析失败：{e}）") from e
            raise
    if suffix == ".epub":
        try:
            return _parse_epub_ebooklib(source_path)
        except Exception as e:
            if od_err is not None:
                raise ValueError(f"EPUB解析失败（opendataloader优先失败：{od_err}；本地解析失败：{e}）") from e
            raise
    raise ValueError("Unsupported file format")


def _parse_pdf_pymupdf(source_path: Path) -> str:
    import fitz  # PyMuPDF

    try:
        doc = fitz.open(str(source_path))
    except Exception as e:
        raise ValueError(f"PDF打开失败：{e}") from e

    out: list[str] = []
    try:
        if getattr(doc, "is_encrypted", False):
            # PyMuPDF: encrypted PDFs may require authenticate(""); keep explicit.
            raise ValueError("PDF已加密，无法解析文本（请提供未加密版本）")

        for page in doc:
            # Strategy 1: plain text extraction
            text = (page.get_text("text") or "").strip()
            if text:
                out.append(text)
                continue

            # Strategy 2: blocks extraction (sometimes works when "text" is empty)
            blocks = page.get_text("blocks") or []
            block_texts: list[str] = []
            for b in blocks:
                # blocks tuples: (x0, y0, x1, y1, "text", block_no, block_type, ...)
                if isinstance(b, (list, tuple)) and len(b) >= 5:
                    t = str(b[4] or "").strip()
                    if t:
                        block_texts.append(t)
            if block_texts:
                out.append("\n".join(block_texts))

    finally:
        try:
            doc.close()
        except Exception:
            pass

    md = "\n\n".join([x for x in out if x]).strip()
    if not md:
        raise ValueError("PDF未提取到可用文本（可能是扫描件/图片型PDF，或文本层缺失）")
    return md


def _parse_epub_ebooklib(source_path: Path) -> str:
    from bs4 import BeautifulSoup
    import ebooklib
    from ebooklib import epub

    # ebooklib 将 ITEM_* 放在包根上；部分旧文档/代码误写为 epub.ITEM_DOCUMENT。
    item_document = getattr(epub, "ITEM_DOCUMENT", None) or ebooklib.ITEM_DOCUMENT

    book = epub.read_epub(str(source_path))

    def _clean_text(text: str) -> str:
        lines = [ln.strip() for ln in (text or "").splitlines()]
        keep: list[str] = []
        prev_blank = False
        for ln in lines:
            if not ln:
                if not prev_blank:
                    keep.append("")
                prev_blank = True
                continue
            keep.append(ln)
            prev_blank = False
        return "\n".join(keep).strip()

    def _pick_title(soup: BeautifulSoup, fallback: str) -> str:
        for selector in ("h1", "h2", "h3", "title"):
            tag = soup.find(selector)
            if tag:
                title = " ".join(tag.get_text(" ", strip=True).split())
                if title:
                    return title[:120]
        return fallback

    # Prefer EPUB spine order to preserve reading sequence.
    ordered_doc_items = []
    seen_ids: set[str] = set()
    for spine_entry in getattr(book, "spine", []) or []:
        item_id = spine_entry[0] if isinstance(spine_entry, (list, tuple)) and spine_entry else None
        if not item_id:
            continue
        item = book.get_item_with_id(item_id)
        if item and item.get_type() == item_document:
            ordered_doc_items.append(item)
            seen_ids.add(item_id)

    for item in book.get_items():
        if item.get_type() != item_document:
            continue
        item_id = getattr(item, "id", None) or ""
        if item_id and item_id in seen_ids:
            continue
        ordered_doc_items.append(item)

    out: list[str] = []
    for idx, item in enumerate(ordered_doc_items, start=1):
        soup = BeautifulSoup(item.get_content(), "html.parser")
        text = _clean_text(soup.get_text("\n"))
        if not text:
            continue
        fallback_title = getattr(item, "get_name", lambda: "")() or f"章节 {idx}"
        title = _pick_title(soup, fallback=fallback_title)
        out.append(f"## {title}\n\n{text}")
    md = "\n\n".join([x for x in out if x]).strip()
    if not md:
        raise ValueError("EPUB未提取到可用文本（可能是空内容或解析失败）")
    return md

