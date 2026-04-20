from __future__ import annotations

import asyncio
import re
from typing import Any
from typing import Awaitable, Callable

from app.utils import strip_suffix
from app.llm_client import LlmError, chat_completion_json, chat_completion_text, llm_enabled


async def convert_markdown_to_skill_bundle_async(
    parsed_markdown: str,
    original_filename: str,
    custom_params: dict,
    progress_reporter: Callable[[int], Awaitable[None]] | None = None,
) -> tuple[str, dict[str, str]]:
    """
    Async version that can safely await LLM calls inside FastAPI background tasks.

    Returns:
      - root skill.md content
      - per-chapter module md files (filename -> content)
    """
    if not llm_enabled():
        raise LlmError("未配置LLM_API_KEY，已禁用兜底规则，无法转换")
    if not (parsed_markdown or "").strip():
        raise LlmError("解析后的Markdown为空，无法转换。请先检查解析结果（parse_file）是否为空/解析是否失败")

    title = (custom_params or {}).get("title") or strip_suffix(original_filename) or "Skill"
    chapters = _split_into_chapters(parsed_markdown)
    if not chapters:
        chapters = [("内容", parsed_markdown.strip())]

    modules: dict[str, str] = {}
    total = max(1, len(chapters))
    max_concurrency = _resolve_chapter_concurrency(custom_params=custom_params or {}, total_chapters=total)
    semaphore = asyncio.Semaphore(max_concurrency)

    async def _handle_one(i: int, ch_title: str, ch_body: str) -> dict[str, Any]:
        module_filename = f"chapter_{i:03d}_{_slug(ch_title) or 'chapter'}.md"
        async with semaphore:
            insight = await _extract_chapter_key_info_via_llm_async(chapter_title=ch_title, chapter_text=ch_body)
        module_content = _render_reference_chapter_markdown(
            chapter_title=ch_title,
            chapter_text=ch_body,
            summary=insight["summary"],
            concepts=insight["concepts"],
        )
        return {
            "index": i,
            "title": ch_title,
            "filename": module_filename,
            "summary": insight["summary"],
            "concepts": insight["concepts"],
            "module_content": module_content,
        }

    if progress_reporter is not None:
        await progress_reporter(70)

    tasks = [
        asyncio.create_task(_handle_one(i, ch_title, ch_body))
        for i, (ch_title, ch_body) in enumerate(chapters, start=1)
    ]
    results: list[dict[str, Any]] = []
    completed = 0
    for task in asyncio.as_completed(tasks):
        item = await task
        results.append(item)
        completed += 1
        if progress_reporter is not None:
            # PRD: progress follows chapter completion count.
            pct = 70 + int(completed / total * 24)
            await progress_reporter(pct)

    results.sort(key=lambda x: int(x["index"]))
    chapter_refs: list[dict[str, Any]] = []
    for item in results:
        modules[item["filename"]] = item["module_content"]
        chapter_refs.append(
            {
                "index": item["index"],
                "title": item["title"],
                "filename": item["filename"],
                "summary": item["summary"],
                "concepts": item["concepts"],
            }
        )

    if progress_reporter is not None:
        await progress_reporter(95)
    root = await _render_main_skill_markdown_async(
        book_title=title,
        chapter_refs=chapter_refs,
        custom_params=custom_params or {},
    )
    return root, modules


async def _extract_chapter_key_info_via_llm_async(*, chapter_title: str, chapter_text: str) -> dict[str, Any]:
    chapter_text = (chapter_text or "").strip()
    if not chapter_text:
        raise LlmError(f"章节内容为空，无法提取关键信息：{chapter_title}")
    system = "你是一个文档整理专家。"
    user = (
        "我现在有一篇篇原始资料。请你针对该资料完成下面这些事：\n"
        "1. 写一段200字左右的总结摘要，提炼出最关键的信息\n"
        "2. 列出文中提到的核心概念（直接列清单即可）\n\n"
        "章节标题：{chapter_title}\n"
        "章节内容：\n"
        "{chapter_text}\n\n"
        "请仅输出JSON，格式如下：\n"
        "{{\"summary\":\"...\",\"concepts\":[\"概念1\",\"概念2\"]}}\n"
        "不要输出任何额外解释。"
    ).format(chapter_title=chapter_title, chapter_text=_clip_text(chapter_text, 16000))

    try:
        data = await chat_completion_json(system=system, user=user)
        summary = str(data.get("summary", "")).strip()
        concepts_raw = data.get("concepts", [])
        concepts: list[str] = []
        if isinstance(concepts_raw, list):
            for item in concepts_raw:
                s = str(item).strip()
                if s:
                    concepts.append(s)
        if not summary:
            raise LlmError("章节摘要为空")
        if not concepts:
            concepts = _heuristic_concepts(chapter_text)
        return {"summary": summary[:300], "concepts": concepts[:8]}
    except Exception:
        # Fallback: use text-mode extraction with regex heuristics.
        text = await chat_completion_text(system=system, user=user)
        summary, concepts = _extract_summary_and_concepts_from_text(text)
        if not summary:
            summary = _heuristic_summary(chapter_text)
        if not concepts:
            concepts = _heuristic_concepts(chapter_text)
        return {"summary": summary[:300], "concepts": concepts[:8]}


def _render_reference_chapter_markdown(
    *,
    chapter_title: str,
    chapter_text: str,
    summary: str,
    concepts: list[str],
) -> str:
    lines: list[str] = [
        f"## {chapter_title}",
        "",
        "### 章节概述",
        (summary or "").strip() or "本章未提取到有效摘要，请结合原文阅读。",
        "",
        "### 核心概念",
    ]
    if concepts:
        lines.extend([f"- {c}" for c in concepts if (c or "").strip()])
    else:
        lines.append("- 本章核心概念未成功提取")
    lines.extend(
        [
            "",
            "### 章节原文",
            (chapter_text or "").strip(),
            "",
        ]
    )
    return "\n".join(lines).strip() + "\n"


async def _render_main_skill_markdown_async(
    *,
    book_title: str,
    chapter_refs: list[dict[str, Any]],
    custom_params: dict[str, Any],
) -> str:
    profile = await _make_skill_profile_async(book_title=book_title, chapter_refs=chapter_refs, custom_params=custom_params)
    name = profile["name"]
    description = profile["description"]

    lines: list[str] = [
        "---",
        f"name: {name}",
        f"description: {description}",
   
        "",
        "---",
        "",
        "#约束",
        "",
        f"定位: 你是一个擅长《{book_title}》相关分析与应用的资深专家。",
        "",
        "在下文中附有一系列可以引用的文件列表，请根据用户的输入信息和章节概述判断应该引用哪个md文件，尽可能准确、最少的的引用文件，不要引用过多不相关的文件",
        "",
        "在找到引用文件后，通过多种方式（发现、归纳、总结）引用文件中的方法论（优先级最高）、分析框架（优先级最高）、思考模式（优先级最高）、思维模型（优先级高）、工具（优先级中）、角度（优先级中）、案例（优先级低）、关键信息（优先级低）、分析结论（优先级低）、观点（优先级低），对用户输入进行逐步推理分析，并按照输出模板给出回答答。",
        "",
        "除了引用文件列表中的文件，不要引用其他文件，也不要编造答案。",
        "",
        "引用文件列表:",
        "",
    ]

    for c in chapter_refs:
        concept_text = "、".join((c.get("concepts") or [])[:3]).strip() and (c.get("summary") or "").strip()
        concept_text = concept_text[:500] if concept_text else "本章主题相关内容"
        lines.extend(
            [
                f"章节{c['index']}",
                f"当涉及{concept_text}时，引用{c['filename']}",
                "",
            ]
        )

    lines.extend(
        [
            "...",
            "",
            "#输出模板",
            "",
            "1. 如果引用文件中有相关的方法论，基于方法论观点进行逐步推理并输出分析结果；如果没有相关方法论，则不输出此部分。",
            "",
            "2. 如果引用文件中有相关的分析框架，基于其输入、输出和前提条件进行逐步推理并输出分析结果；如果没有相关分析框架，则不输出此部分。",
            "",
            "3. 如果引用文件中有相关的思考模式，基于其输入、输出和边界条件进行逐步推理并输出分析结果；如果没有相关思考模式，则不输出此部分。",
            "",
            "4. 如果引用文件中有相关的思维模型，基于模型框架进行逐步推理并输出分析结果；如果没有相关思维模型，则不输出此部分。",
            "",
            "5. 如果引用文件中有相关的工具，基于工具使用说明进行逐步推理并输出分析结果；如果没有相关工具，则不输出此部分。",
            "",
            "6. 如果引用文件中有相关的看待事物角度，基于该角度进行逐步推理并输出分析结果；如果没有相关角度，则不输出此部分。",
            "",
            "7. 如果引用文件中有相关的关键信息，基于关键信息进行逐步推理并输出分析结果；如果没有相关关键信息，则不输出此部分。",
            "",
            "8. 如果引用文件中有相关案例，基于案例进行逐步推理，并根据分析结果给出一个案例；如果没有相关案例，则不输出案例。",
            "",
            "9. 如果引用章节不涉及相关信息、分析结论、观点等，请如实回答，严禁编造答案。",
            "",
            "10. 综合以上逐步推理结果，给出最终结论。",
            "",
            "11. 基于上述内容生成分析报告，文件名从用户输入中提炼，后缀为 `.md`，格式为 Markdown 文件。",
            "",
        ]
    )
    return "\n".join(lines).strip() + "\n"


async def _make_skill_profile_async(
    *,
    book_title: str,
    chapter_refs: list[dict[str, Any]],
    custom_params: dict[str, Any],
) -> dict[str, str]:
    name_from_user = str((custom_params or {}).get("name", "")).strip()
    describe_from_user = str((custom_params or {}).get("description", "")).strip()
    if name_from_user and describe_from_user:
        return {"name": _to_skill_name(name_from_user), "description": describe_from_user}

    chapter_outline = []
    for c in chapter_refs[:12]:
        chapter_outline.append(
            f"- {c.get('title', '')}: {(c.get('summary', '') or '').strip()[:80]}"
        )
    user = (
        "请基于以下书籍章节摘要，生成Skill主文件需要的两个字段：\n"
        "1) name: 书籍内容抽象后的技能名称（中文，尽量简短）\n"
        "2) description: 精确的触发关键词（中文，逗号分隔，8-20个字）\n"
        "仅输出JSON：{{\"name\":\"...\",\"description\":\"...\"}}\n\n"
        "书名：{book_title}\n"
        "章节摘要：\n{outline}"
    ).format(book_title=book_title, outline="\n".join(chapter_outline))
    try:
        data = await chat_completion_json(system="你是一个Skill命名助手。", user=user)
        name = str(data.get("name", "")).strip() or name_from_user or f"{book_title} skill"
        description_val = (
            str(data.get("description", "") or data.get("descibe", "")).strip()
            or describe_from_user
            or _fallback_description(chapter_refs)
        )
        return {"name": _to_skill_name(name)[:80], "description": description_val[:120]}
    except Exception:
        name = name_from_user or f"{book_title} skill"
        description_val = describe_from_user or _fallback_description(chapter_refs)
        return {"name": _to_skill_name(name)[:80], "description": description_val[:120]}


def _extract_summary_and_concepts_from_text(text: str) -> tuple[str, list[str]]:
    raw = (text or "").strip()
    if not raw:
        return "", []
    lines = [ln.strip(" -\t") for ln in raw.splitlines() if ln.strip()]
    summary = lines[0] if lines else ""
    if len(summary) < 30 and len(lines) > 1:
        summary = " ".join(lines[:2])
    concepts: list[str] = []
    for ln in lines[1:]:
        if len(concepts) >= 8:
            break
        if 1 <= len(ln) <= 32:
            concepts.append(ln)
    return summary, concepts


def _heuristic_summary(text: str) -> str:
    sentences = [s.strip() for s in re.split(r"[。!?！？]\s*", text or "") if s.strip()]
    if not sentences:
        return "本章主要说明相关主题的核心内容、概念与应用方法。"
    out = "。".join(sentences[:3]).strip()
    if out and not out.endswith("。"):
        out += "。"
    return out[:260]


def _heuristic_concepts(text: str) -> list[str]:
    concepts: list[str] = []
    for b in _extract_bullets(text, max_items=10):
        s = b.lstrip("- ").strip()
        if s and s not in concepts:
            concepts.append(s[:32])
        if len(concepts) >= 8:
            break
    if concepts:
        return concepts
    candidates = [s.strip() for s in re.split(r"[，、；;。.!?\n]", text or "") if s.strip()]
    for c in candidates:
        if 2 <= len(c) <= 20 and c not in concepts:
            concepts.append(c)
        if len(concepts) >= 8:
            break
    return concepts


def _fallback_description(chapter_refs: list[dict[str, Any]]) -> str:
    words: list[str] = []
    for c in chapter_refs:
        for w in (c.get("concepts") or [])[:2]:
            ws = str(w).strip()
            if ws and ws not in words:
                words.append(ws)
            if len(words) >= 5:
                break
        if len(words) >= 5:
            break
    if not words:
        return "章节分析,知识提炼,结构化回答"
    return ",".join(words[:5])


def _resolve_chapter_concurrency(*, custom_params: dict[str, Any], total_chapters: int) -> int:
    """
    Determine effective chapter extraction concurrency.
    - default: 6
    - configurable via custom_params["chapter_concurrency"]
    - bounded to protect upstream LLM and local resources
    """
    raw = custom_params.get("chapter_concurrency", 6)
    try:
        val = int(raw)
    except Exception:
        val = 6
    val = max(1, min(16, val))
    return min(val, max(1, total_chapters))


def convert_markdown_to_skill_bundle(
    parsed_markdown: str,
    original_filename: str,
    custom_params: dict,
) -> tuple[str, dict[str, str]]:
    """
    Returns:
      - root skill.md content
      - per-chapter module md files (filename -> content)
    """
    raise RuntimeError("已禁用同步兜底转换，请使用convert_markdown_to_skill_bundle_async")
    title = (custom_params or {}).get("title") or strip_suffix(original_filename) or "Skill"
    version = (custom_params or {}).get("version") or "v1.0"
    author = (custom_params or {}).get("author") or ""

    chapters = _split_into_chapters(parsed_markdown)
    modules: dict[str, str] = {}
    toc_lines: list[str] = []

    for i, (ch_title, ch_body) in enumerate(chapters, start=1):
        module_filename = f"chapter_{i:03d}_{_slug(ch_title) or 'chapter'}.md"
        modules[module_filename] = _render_chapter_module(ch_title, ch_body, book_title=title)
        toc_lines.append(f"- [{ch_title}](./{module_filename})")

    description = (custom_params or {}).get("description") or _make_description(parsed_markdown)
    if llm_enabled() and not (custom_params or {}).get("description"):
        try:
            # NOTE: sync path cannot safely call async LLM in FastAPI tasks; keep best-effort heuristic.
            description = description
        except Exception:
            pass

    root_lines: list[str] = [
        f"# {title}",
        f"## 版本：{version}",
        f"## 作者：{author}".rstrip(),
        "## 描述",
        description.strip() or "（由系统根据书籍内容自动生成摘要）",
        "",
        "## 章节模块（按需加载）",
    ]
    root_lines.extend(toc_lines if toc_lines else ["- （未识别到章节结构，已生成单一模块）"])
    root_lines.extend(
        [
            "",
            "## 备注",
            "本Skill由书籍自动转换生成，可根据需求二次编辑",
            "",
        ]
    )
    root = "\n".join(root_lines)

    if not modules:
        modules["chapter_001_content.md"] = _render_chapter_module("内容", parsed_markdown, book_title=title)
        # NOTE: placeholder line already has a leading "- "
        root = root.replace("（未识别到章节结构，已生成单一模块）", "[内容](./chapter_001_content.md)")

    return root, modules


def _render_chapter_module(title: str, body: str, *, book_title: str) -> str:
    raise RuntimeError("已禁用同步章节兜底渲染，请使用_render_chapter_module_async")


async def _render_chapter_module_async(title: str, body: str, *, book_title: str) -> str:
    body = (body or "").strip()
    if not body:
        raise LlmError(f"章节内容为空，无法转换：{title}")

    last_err: Exception | None = None
    llm_md: str | None = None
    for attempt in range(1, 4):
        if attempt == 1:
            llm_md = await _render_chapter_module_via_llm_async(
                book_title=book_title, chapter_title=title, chapter_text=body
            )
        else:
            llm_md = await _repair_chapter_module_via_llm_async(
                book_title=book_title,
                chapter_title=title,
                chapter_text=body,
                previous_markdown=llm_md or "",
                error_message=str(last_err or "格式校验失败"),
            )

        llm_md = _sanitize_skill_markdown(llm_md)
        try:
            _validate_chapter_module_or_raise(llm_md, expected_title=title)
            return llm_md
        except Exception as e:
            last_err = e
            continue

    # Final fallback: generate a strictly valid module without LLM so conversion doesn't stall.
    fallback = _render_chapter_module_fallback(title=title, body=body)
    try:
        _validate_chapter_module_or_raise(fallback, expected_title=title)
        return fallback
    except Exception:
        raise LlmError(f"章节模块生成失败：{last_err}")


async def _render_chapter_module_via_llm_async(*, book_title: str, chapter_title: str, chapter_text: str) -> str:
    system = (
        "你是一个严格的Markdown Skill模块生成器。"
        "只允许使用Markdown基础语法（标题、段落、列表）。禁止表格、图片、代码块、引用块。"
        "输出必须可直接保存为md文件。"
    )
    user = (
        "请把下面书籍章节内容，提炼为一个Skill章节模块Markdown。要求：\n"
        "1) 第一行必须是：## {chapter_title}\n"
        "2) 必须包含三个小节且顺序固定：\n"
        "### 核心知识点（用无序列表，3-8条，避免空泛）\n"
        "### 关键内容（用短段落或列表，最多6段，避免冗余）\n"
        "### 加载的前提条件（用无序列表，2-5条，说明何时需要加载本章）\n"
        "3) 不要出现多余的顶级信息（不要写版本/作者/备注）。\n"
        "4) 禁止出现表格、图片、代码块、复杂符号。\n\n"
        "书名：{book_title}\n"
        "章节标题：{chapter_title}\n"
        "章节原文：\n"
        "{chapter_text}\n\n"
        "请直接输出Markdown，不要输出JSON，不要输出任何解释性文字。"
    ).format(book_title=book_title, chapter_title=chapter_title, chapter_text=_clip_text(chapter_text, 12000))

    md = await chat_completion_text(system=system, user=user)
    if not md.strip():
        raise LlmError("LLM未返回Markdown内容")
    return md.strip() + "\n"


async def _repair_chapter_module_via_llm_async(
    *,
    book_title: str,
    chapter_title: str,
    chapter_text: str,
    previous_markdown: str,
    error_message: str,
) -> str:
    """
    Repair pass when strict validator rejects the initial output.
    Keep content concise; focus on satisfying the required structure and bullet counts.
    """
    system = (
        "你是一个严格的Markdown Skill章节模块修复器。"
        "只允许使用Markdown基础语法（标题、段落、列表）。禁止表格、图片、代码块、引用块。"
        "你的任务是修复格式以满足校验要求，而不是扩写长内容。"
    )
    user = (
        "下面这段Markdown章节模块未通过校验，请你按规则修复后重新输出完整Markdown。\n\n"
        "校验失败原因：{error}\n\n"
        "必须满足：\n"
        "1) 第一行必须是：## {chapter_title}\n"
        "2) 必须包含三个小节且顺序固定：\n"
        "### 核心知识点（用无序列表，3-8条，且每条以'- '开头）\n"
        "### 关键内容（短段落或列表，最多6段/列表）\n"
        "### 加载的前提条件（用无序列表，2-5条，且每条以'- '开头）\n"
        "3) 禁止出现表格、图片、代码块、引用块、JSON。\n"
        "4) 不要输出任何解释性文字，只输出修复后的Markdown。\n\n"
        "章节标题：{chapter_title}\n"
        "章节原文（供参考，不要照抄）：\n"
        "{chapter_text}\n\n"
        "原始输出（需要你修复）：\n"
        "{prev}\n"
    ).format(
        error=(error_message or "").strip(),
        chapter_title=chapter_title,
        chapter_text=_clip_text(chapter_text, 8000),
        prev=_clip_text(previous_markdown, 6000),
    )

    md = await chat_completion_text(system=system, user=user)
    if not md.strip():
        raise LlmError("LLM未返回修复后的Markdown内容")
    return md.strip() + "\n"


def _render_chapter_module_fallback(*, title: str, body: str) -> str:
    """
    Deterministic fallback module renderer that always satisfies the strict validator.
    It uses simple extraction heuristics to keep content relevant.
    """
    bullets = _extract_bullets(body, max_items=8)
    # Ensure 3-8 bullets
    if len(bullets) < 3:
        # pad with generic but safe bullets based on title
        pad = [
            f"- 识别本章主题：{title}",
            "- 提炼关键概念与术语的定义与边界",
            "- 归纳可复用的方法/步骤/清单",
        ]
        for b in pad:
            if len(bullets) >= 3:
                break
            bullets.append(b)
    bullets = bullets[:8]

    key_paras = _extract_key_paragraphs(body, max_paragraphs=4)
    if not key_paras:
        key_paras = [body[:400].strip()] if body.strip() else []
    # Keep concise: at most 6 blocks, each <= 220 chars
    key_paras = [p.replace("\r", "").strip() for p in key_paras if p.strip()]
    key_paras = [p[:220] for p in key_paras][:6]

    pre = [
        "- 当你需要复述/讲解本章要点时加载",
        "- 当你要把本章方法落到具体写作/工作任务时加载",
    ]
    pre = pre[:5]

    lines: list[str] = [
        f"## {title}",
        "### 核心知识点",
        *bullets,
        "",
        "### 关键内容",
    ]
    if key_paras:
        lines.extend(key_paras)
    else:
        lines.append("本章内容较少，请结合原文补充关键细节。")
    lines.extend(
        [
            "",
            "### 加载的前提条件",
            *pre,
            "",
        ]
    )
    return "\n".join(lines).strip() + "\n"

async def _make_description_via_llm_async(*, book_title: str, parsed_markdown: str) -> str:
    system = (
        "你是一个Skill描述生成器。"
        "目标是生成简洁、准确的书籍Skill描述。"
        "只输出纯文本（不要使用表格、代码块、图片）。"
    )
    user = (
        "请从以下解析后的书籍Markdown中，优先提取“前言/简介/序言/导读”等内容作为Skill描述；"
        "如果找不到明确前言简介，则生成整本书的核心内容摘要。要求：\n"
        "- 80到200字中文为宜\n"
        "- 不要出现乱码字符、页码、版权页信息、ICS编号等杂项\n"
        "- 不要使用Markdown标题，只输出一段纯文本\n\n"
        "书名：{book_title}\n"
        "解析Markdown：\n"
        "{md}\n\n"
        "请直接输出描述文本，不要输出JSON，不要输出任何解释性文字。"
    ).format(book_title=book_title, md=_clip_text(parsed_markdown, 20000))

    desc = await chat_completion_text(system=system, user=user)
    if not isinstance(desc, str) or not desc.strip():
        raise LlmError("LLM未返回描述文本")
    # minimal cleanup
    desc = re.sub(r"\s+", " ", desc).strip()
    desc = re.sub(r"[`>#\[\]\(\)\|]", "", desc).strip()
    return desc[:400]


def _split_into_chapters(md: str) -> list[tuple[str, str]]:
    lines = (md or "").splitlines()
    chapters: list[tuple[str, list[str]]] = []
    current_title: str | None = None
    current_body: list[str] = []

    def flush() -> None:
        nonlocal current_title, current_body
        if current_title is not None:
            chapters.append((current_title.strip(), current_body[:]))
        current_title, current_body = None, []

    header_re = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
    for ln in lines:
        m = header_re.match(ln.strip())
        if m and len(m.group(1)) <= 2:  # treat # / ## as chapter
            flush()
            current_title = m.group(2)
        else:
            if current_title is None and ln.strip():
                current_title = "前置内容"
            current_body.append(ln)
    flush()

    # prune tiny chapters
    out: list[tuple[str, str]] = []
    for t, body_lines in chapters:
        body = "\n".join(body_lines).strip()
        if len(body) < 200 and len(chapters) > 1:
            continue
        out.append((t, body))
    return out


def _extract_bullets(text: str, max_items: int) -> list[str]:
    if not text:
        return []
    # naive: pick first sentences / list-like lines
    bullets: list[str] = []
    for ln in text.splitlines():
        s = ln.strip()
        if not s:
            continue
        if s.startswith(("-", "*", "•")):
            bullets.append(f"- {s.lstrip('-*• ').strip()}")
        if len(bullets) >= max_items:
            break
    if bullets:
        return bullets
    sentences = re.split(r"[。.!?]\s*", text)
    for s in sentences:
        s = s.strip()
        if 10 <= len(s) <= 80:
            bullets.append(f"- {s}")
        if len(bullets) >= max_items:
            break
    return bullets


def _extract_key_paragraphs(text: str, max_paragraphs: int) -> list[str]:
    paras = [p.strip() for p in re.split(r"\n\s*\n", text or "") if p.strip()]
    return paras[:max_paragraphs]


def _make_description(md: str) -> str:
    # best-effort: pick first reasonably long paragraph and de-duplicate noisy lines
    text = (md or "").strip()
    if not text:
        return ""

    # remove very short / repetitive lines (common from PDF OCR artifacts)
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    filtered: list[str] = []
    seen = set()
    for ln in lines[:200]:
        if len(ln) < 6:
            continue
        if ln in seen:
            continue
        seen.add(ln)
        # skip lines that look like catalogue fragments / junk tokens
        if re.fullmatch(r"[A-Za-z0-9 ._/-]{1,30}", ln):
            continue
        if re.search(r"\bICS\b", ln) or re.search(r"\bISBN\b", ln):
            continue
        filtered.append(ln)
        if len(filtered) >= 30:
            break

    cleaned = "\n".join(filtered)
    paras = [p.strip() for p in re.split(r"\n\s*\n", cleaned) if p.strip()]
    for p in paras:
        if len(p) >= 50:
            return p[:600]
    if paras:
        return paras[0][:600]
    return ""


def _slug(s: str) -> str:
    s = (s or "").strip().lower()
    s = re.sub(r"\s+", "_", s)
    s = re.sub(r"[^a-z0-9_\u4e00-\u9fff-]+", "", s)
    return s[:40]


def _to_skill_name(title: str) -> str:
    """
    Skill YAML frontmatter `name` constraint:
    - lowercase
    - no spaces
    - hyphen allowed (kebab-case)
    - keep it short and predictable
    """
    s = (title or "").strip().lower()
    # replace whitespace/underscores with hyphen
    s = re.sub(r"[\s_]+", "-", s)
    # keep ascii letters/numbers/hyphen only
    s = re.sub(r"[^a-z0-9-]+", "-", s)
    s = re.sub(r"-{2,}", "-", s).strip("-")
    return (s or "skill")[:64]


def _render_yaml_frontmatter(*, name: str, description: str) -> str:
    name = _to_skill_name(name)
    desc = (description or "").strip()
    # keep description one line for YAML safety
    desc = re.sub(r"\s+", " ", desc)
    desc = desc.replace("\n", " ").strip()
    # avoid YAML special characters breaking parsing
    desc = desc.replace(":", "：")
    return "\n".join(["---", f"name: {name}", f"description: {desc}", "---"]).strip()


async def _render_root_body_via_llm_async(
    *,
    book_title: str,
    author: str,
    version: str,
    description: str,
    parsed_markdown: str,
) -> str:
    """
    Generate the Markdown body for the root skill file.
    This is the "detailed instructions" that are only loaded when the skill is activated.
    """
    system = (
        "你是一个严格的Skill（给智能体用）Markdown指令生成器。"
        "只允许使用Markdown基础语法（标题、段落、列表、表格、代码块、引用块）。"
        "不要输出YAML frontmatter（它会由系统单独添加）。"
    )
    user = (
        "请把下面书籍内容提炼为一个可直接给智能体使用的Skill正文（Markdown Body）。要求：\n"
        "1) 第一行必须是：# {book_title} Skill\n"
        "2) 正文必须包含且顺序固定（标题可微调，但语义要一致）：\n"
        "   - ## 一、角色定义（1-2段）\n"
        "   - ## 二、核心能力（用有序列表，4-8条，每条具体可执行）\n"
        "   - ## 三、工作流程（至少3个步骤；每步用### 步骤X：...，并配2-6条要点）\n"
        "   - ## 四、规则约束（5-12条，编号列表）\n"
        "   - ## 五、示例展示（至少1组✅好的 + 1组❌差的，避免虚构夸张承诺）\n"
        "   - ## 六、输出格式（用清晰模板，便于复制）\n"
        "3) 内容要围绕“触发场景→该怎么做→怎么输出”，写成指令，而不是书评/摘要。\n"
        "4) 禁止出现图片。\n"
        "5) 语言：中文。\n\n"
        "书名：{book_title}\n"
        "作者：{author}\n"
        "版本：{version}\n"
        "描述（可参考）：{description}\n"
        "书籍解析Markdown（节选）：\n"
        "{md}\n\n"
        "请直接输出Markdown正文，不要输出任何解释性文字。"
    ).format(
        book_title=book_title or "Skill",
        author=(author or "").strip(),
        version=(version or "").strip(),
        description=(description or "").strip(),
        md=_clip_text(parsed_markdown, 24000),
    )

    md = await chat_completion_text(system=system, user=user)
    if not isinstance(md, str) or not md.strip():
        raise LlmError("LLM未返回Skill正文Markdown")
    return md.strip() + "\n"


def _validate_root_skill_body_or_raise(md: str) -> None:
    """
    Minimal validation for the new skill spec:
    - must include headings and key sections
    - must not include YAML frontmatter (it's added separately)
    """
    if not (md or "").strip():
        raise LlmError("Skill正文为空")

    if md.lstrip().startswith("---"):
        raise LlmError("Skill正文不应包含YAML Frontmatter（应由系统生成）")

    required = [
        "## 一、角色定义",
        "## 二、核心能力",
        "## 三、工作流程",
        "## 四、规则约束",
        "## 五、示例展示",
        "## 六、输出格式",
    ]
    missing = [h for h in required if h not in md]
    if missing:
        raise LlmError(f"Skill正文缺少必要章节：{', '.join(missing)}")


def _clip_text(s: str, max_chars: int) -> str:
    s = (s or "").strip()
    return s if len(s) <= max_chars else (s[: max_chars - 20] + "\n（内容过长已截断）")


def _sanitize_skill_markdown(md: str) -> str:
    """
    Enforce PRD format constraints:
    - basic markdown only (headings, paragraphs, lists)
    - no tables, images, code fences, blockquotes
    """
    if not md:
        return ""

    out_lines: list[str] = []
    in_code = False
    for raw in md.splitlines():
        line = raw.rstrip()

        if line.strip().startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue

        s = line.lstrip()
        if s.startswith(">"):
            continue
        if "![" in line and "](" in line:
            continue
        # drop simple markdown tables
        if "|" in line and re.search(r"\|", line):
            if re.search(r"^\s*\|?.+\|.+\|?\s*$", line):
                continue
        out_lines.append(line)

    cleaned = "\n".join(out_lines).strip()
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned) + "\n"
    return cleaned


def _looks_like_valid_chapter_module(md: str, expected_title: str) -> bool:
    if not md or not expected_title:
        return False
    lines = [ln.strip() for ln in md.splitlines() if ln.strip()]
    if not lines or lines[0] != f"## {expected_title}":
        return False
    required = ["### 核心知识点", "### 关键内容", "### 加载的前提条件"]
    return all(any(ln.strip() == r for ln in lines) for r in required)


def _validate_chapter_module_or_raise(md: str, *, expected_title: str) -> None:
    """
    Strong validation to match PRD chapter module requirements:
    - first non-empty line: "## {title}"
    - contains 3 sections in order
    - 核心知识点: 3-8 bullet lines
    - 关键内容: 1-6 paragraphs or bullet lines
    - 加载的前提条件: 2-5 bullet lines
    """
    if not md.strip():
        raise LlmError("LLM输出为空")

    lines = [ln.rstrip() for ln in md.splitlines()]
    non_empty = [ln.strip() for ln in lines if ln.strip()]
    if not non_empty or non_empty[0] != f"## {expected_title}":
        raise LlmError(f"章节模块标题不正确，期望：'## {expected_title}'")

    # find section indices
    def idx(h: str) -> int:
        for i, ln in enumerate(lines):
            if ln.strip() == h:
                return i
        return -1

    i_core = idx("### 核心知识点")
    i_key = idx("### 关键内容")
    i_pre = idx("### 加载的前提条件")
    if min(i_core, i_key, i_pre) < 0 or not (i_core < i_key < i_pre):
        raise LlmError("章节模块缺少必要小节或顺序不正确")

    def section_lines(start: int, end: int) -> list[str]:
        out: list[str] = []
        for ln in lines[start + 1 : end]:
            s = ln.strip()
            if not s:
                continue
            out.append(s)
        return out

    core_lines = section_lines(i_core, i_key)
    key_lines = section_lines(i_key, i_pre)
    pre_lines = section_lines(i_pre, len(lines))

    core_bullets = [s for s in core_lines if s.startswith("- ")]
    pre_bullets = [s for s in pre_lines if s.startswith("- ")]
    if not (3 <= len(core_bullets) <= 8):
        raise LlmError("核心知识点必须为无序列表，且条目数需在3-8条")
    if not (2 <= len(pre_bullets) <= 5):
        raise LlmError("加载的前提条件必须为无序列表，且条目数需在2-5条")

    # key content: allow paragraphs or bullets, but not empty, cap at 6 blocks
    if not key_lines:
        raise LlmError("关键内容不能为空")
    # rough block count by blank lines in original snippet
    if len(key_lines) > 60:
        raise LlmError("关键内容过长，请压缩到最多6段/列表")

