# -*- coding: utf-8 -*-
"""指南出处：统一的来源结构、人工编辑格式、可信度统计与 AI 引文校验。

一条来源固定包含来源名称、版本/年份、定位、原文摘录和可选链接。
本模块不负责判断临床内容是否正确，也不替用户“补造”引文。
"""

from __future__ import annotations

import re
from typing import Any


SOURCE_FIELDS = (
    ("guideline", "来源名称"),
    ("edition", "版本/年份"),
    ("locator", "章节/页码/条目"),
    ("quote", "原文摘录"),
    ("url", "原文链接（可选）"),
)


def _clean(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


def normalize_source(raw: Any) -> dict:
    """把单条来源规整为固定字段，保留 AI 校验标记（quote_matched）。"""
    if not isinstance(raw, dict):
        return {}
    source = {key: _clean(raw.get(key, "")) for key, _ in SOURCE_FIELDS}
    if source.get("url") and not re.match(r"^https?://", source["url"], re.I):
        source["url"] = ""
    if raw.get("quote_matched"):
        source["quote_matched"] = True
    if raw.get("support"):
        source["support"] = _clean(raw.get("support"))[:300]
    return source


def normalize_sources(value: Any) -> list[dict]:
    if isinstance(value, str):
        sources, _ = parse_sources_text(value)
        return sources
    if not isinstance(value, list):
        return []
    result = []
    seen = set()
    for raw in value:
        source = normalize_source(raw)
        signature = (source.get("guideline", ""), source.get("quote", ""))
        if any(source.values()) and signature not in seen:
            seen.add(signature)
            result.append(source)
    return result


def format_sources_text(sources: Any) -> str:
    """转为审核页可编辑的文本：每条来源占一行，字段用竖线分隔。"""
    lines = []
    for source in normalize_sources(sources):
        parts = [source.get(key, "").replace("|", "｜").replace("｜", "／") for key, _ in SOURCE_FIELDS if key != "url"]
        url = source.get("url", "")
        if url:
            parts.append(url)
        lines.append(" | ".join(parts))
    return "\n".join(lines)


def parse_sources_text(text: str) -> tuple[list[dict], list[str]]:
    """解析审核页文本；返回（有效来源，错误说明）。"""
    sources: list[dict] = []
    errors: list[str] = []
    for number, raw_line in enumerate((text or "").splitlines(), 1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        parts = [part.strip() for part in re.split(r"\s*[|｜]\s*", line, maxsplit=4)]
        if len(parts) < 4:
            errors.append(
                f"第 {number} 行需要至少四段：来源名称 | 版本/年份 | 章节/页码/条目 | 原文摘录"
            )
            continue
        source = normalize_source(
            {
                "guideline": parts[0],
                "edition": parts[1],
                "locator": parts[2],
                "quote": parts[3],
                "url": parts[4] if len(parts) > 4 else "",
            }
        )
        missing = [label for key, label in SOURCE_FIELDS[:4] if not source.get(key)]
        if missing:
            errors.append(f"第 {number} 行缺少：{'、'.join(missing)}")
            continue
        sources.append(source)
    return sources, errors


def valid_sources(record: Any) -> list[dict]:
    """至少有来源名称和原文摘录，才算一条可展示的出处。"""
    return [
        source
        for source in normalize_sources(record.get("sources", []) if isinstance(record, dict) else [])
        if source.get("guideline") and source.get("quote")
    ]


def source_is_complete(source: dict) -> bool:
    """用于发布门禁：有名称、有原文摘录，并且能定位到版本或章节/页码。"""
    return bool(
        source.get("guideline")
        and source.get("quote")
        and (source.get("edition") or source.get("locator"))
    )


def source_incomplete_reason(source: dict) -> str:
    missing = [label for key, label in SOURCE_FIELDS[:4] if not source.get(key)]
    return "缺少：" + "、".join(missing) if missing else ""


def source_citation(source: dict) -> str:
    guideline = source.get("guideline", "").strip()
    if guideline and not guideline.startswith("《"):
        guideline = f"《{guideline}》"
    tail_parts = []
    for value in (source.get("edition", ""), source.get("locator", "")):
        value = (value or "").strip()
        # 标题里已经带“（2026年版）”时不再重复追加同一版本。
        year_only = re.fullmatch(r"((?:19|20)\d{2})年版?", value)
        already_in_title = value and value in guideline
        if year_only and year_only.group(1) in guideline:
            already_in_title = True
        if value and not already_in_title:
            tail_parts.append(value)
    tail = " · ".join(tail_parts)
    return f"{guideline}（{tail}）" if tail else guideline


def assess_trust(data: dict) -> dict:
    """同时检查卡片和问诊项，避免把“有卡片”误当成“有依据”。"""
    cards = data.get("cards", []) or []
    framework = data.get("record_framework", {}) or {}
    card_by_name = {card.get("name"): card for card in cards if card.get("name")}
    card_states = []
    for card in cards:
        sources = valid_sources(card)
        approved = card.get("status") == "已审定"
        complete = any(source_is_complete(source) for source in sources)
        general = card.get("evidence_type") == "general_knowledge" and not complete
        card_states.append(
            {
                "name": card.get("name", "未命名"),
                "approved": approved,
                "sources": len(sources),
                "complete": complete,
                "general_knowledge": general,
                "ok": approved and (complete or general),
            }
        )

    items = []
    for section in framework.get("sections", []) or []:
        for item in section.get("items", []) or []:
            direct = valid_sources(item)
            card = card_by_name.get(item.get("card") or "")
            via_card = valid_sources(card) if card else []
            effective = direct or via_card
            items.append(
                {
                    "section": section.get("name", ""),
                    "field": item.get("field") or item.get("question") or "",
                    "direct": bool(direct),
                    "via_card": card.get("name") if via_card else "",
                    "complete": any(source_is_complete(source) for source in effective),
                    "has_source": bool(effective),
                }
            )

    approved_cards = sum(1 for state in card_states if state["approved"])
    sourced_cards = sum(1 for state in card_states if state["sources"])
    complete_cards = sum(1 for state in card_states if state["complete"])
    general_cards = sum(1 for state in card_states if state["general_knowledge"])
    traceable_items = sum(1 for item in items if item["has_source"])
    locatable_items = sum(1 for item in items if item["complete"])
    return {
        "cards": len(cards),
        "approved_cards": approved_cards,
        "sourced_cards": sourced_cards,
        "complete_cards": complete_cards,
        "general_cards": general_cards,
        "cards_with_evidence": complete_cards + general_cards,
        "items": len(items),
        "traceable_items": traceable_items,
        "locatable_items": locatable_items,
        "missing_item_names": [
            f"{item['section']} · {item['field']}" for item in items if not item["has_source"]
        ],
        "unapproved_card_names": [state["name"] for state in card_states if not state["approved"]],
        "unsourced_card_names": [state["name"] for state in card_states if not state["complete"] and not state["general_knowledge"]],
        "card_states": card_states,
    }


def publish_blockers(data: dict, require_all_items: bool = False) -> list[str]:
    """共享版发布前的出处门禁；卡片造不了假，问诊项覆盖度单独统计。"""
    summary = assess_trust(data)
    blockers = []
    if summary["approved_cards"] < summary["cards"]:
        missing = summary["cards"] - summary["approved_cards"]
        blockers.append(f"仍有 {missing} 张知识卡未标记为“已审定”")
    if summary["cards_with_evidence"] < summary["cards"]:
        missing = summary["cards"] - summary["cards_with_evidence"]
        blockers.append(f"仍有 {missing} 张知识卡缺少可定位的原文出处")
    if require_all_items and summary["locatable_items"] < summary["items"]:
        missing = summary["items"] - summary["locatable_items"]
        blockers.append(f"仍有 {missing} 个问诊项没有可定位的依据（直接注明或关联已注明出处的卡片）")
    return blockers


_REFERENCE_MARK = re.compile(r"[\[［]\s*\d+(?:\s*[-–,，、]\s*\d+)*\s*[\]］]")
_MATCH_STRIP = re.compile(r"[\s，。；：、,.!?:;\"'“”‘’（）()\[\]【】《》<>《》—–\-]+")


def _match_key(text: str) -> str:
    # 上标参考文献编号常被 PDF 抽成 [16] / ［16-17］；模型或人工摘录时可能省略，不应据此判为不匹配。
    without_refs = _REFERENCE_MARK.sub("", text or "")
    return _MATCH_STRIP.sub("", without_refs).lower()


def split_guideline_sources(full_text: str) -> list[tuple[str, str]]:
    """按上传时写入的「【来源：名称】」标记还原每份材料，供逐字核对。"""
    pattern = re.compile(r"【来源：([^】]+)】")
    matches = list(pattern.finditer(full_text or ""))
    if not matches:
        return [("上传材料", full_text or "")]
    result = []
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(full_text)
        result.append((match.group(1).strip(), full_text[match.end() : end]))
    return result


def locator_is_verified(locator: str, source_text: str) -> bool:
    """章节/页码提示必须能在对应原文中找到，避免模型编造精确位置。"""
    if not (locator or "").strip():
        return False
    body = _match_key(source_text)
    candidates = [locator]
    stripped = re.sub(r"[（(][^）)]*[）)]", "", locator)
    if stripped != locator:
        candidates.append(stripped)
    return any(_match_key(candidate) and _match_key(candidate) in body for candidate in candidates)


def verify_generated_sources(result: dict, full_text: str) -> tuple[dict, dict]:
    """只保留能在上传原文中逐字命中的 AI 引文，并按真实材料名归属。

    AI 可能改写、拼接或编造原文。这里采用保守策略：未命中的引文直接丢弃，
    卡片仍可作为“草稿”保留，但不能据此进入已审定共享版。
    """
    segments = [(name, _match_key(text), text) for name, text in split_guideline_sources(full_text)]
    stats = {"kept": 0, "dropped": 0}

    def verify_record(record: dict) -> None:
        kept = []
        for raw in normalize_sources(record.get("sources", [])):
            quote_key = _match_key(raw.get("quote", ""))
            if len(quote_key) < 8:
                stats["dropped"] += 1
                continue
            matched = next(((name, original) for name, body, original in segments if quote_key in body), None)
            matched_name = matched[0] if matched else ""
            if not matched_name:
                stats["dropped"] += 1
                continue
            year = re.search(r"(?:19|20)\d{2}", raw.get("edition", "") or matched_name or raw.get("guideline", ""))
            raw["guideline"] = matched_name
            raw["edition"] = raw.get("edition") or (f"{year.group(0)}年版" if year else "")
            if raw.get("locator") and not locator_is_verified(raw["locator"], matched[1]):
                raw["locator"] = ""
            raw["quote_matched"] = True
            kept.append(raw)
            stats["kept"] += 1
        if kept:
            record["sources"] = kept
        else:
            record.pop("sources", None)

    for card in result.get("cards", []) or []:
        verify_record(card)
    for section in result.get("record_framework", {}).get("sections", []) or []:
        for item in section.get("items", []) or []:
            verify_record(item)
    return result, stats
