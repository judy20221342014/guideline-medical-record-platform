# -*- coding: utf-8 -*-
"""从已归档指南中给知识卡自动找原文出处：检索候选 → 模型择句 → 原文核对。

只负责给卡片补 sources；“是否已审定”仍由审核人决定。
模型只能在候选片段里选原句，任何无法在原文逐字命中的引文都会被拒绝。
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from pathlib import Path
from typing import Any

from src import llm
from src.auth import valid_username
from src.provenance import _match_key as match_key, locator_is_verified, normalize_source, split_guideline_sources, valid_sources


PROJECT_ROOT = Path(__file__).resolve().parents[1]
MATERIALS_ROOT = PROJECT_ROOT / "data" / "资料库"
USER_MATERIALS_ROOT = PROJECT_ROOT / "data" / "我的指南"


def user_materials_root(user: str) -> Path:
    """每个登录用户自己的指南归档目录；用户名经过白名单校验，避免路径穿越。"""
    name = (user or "").strip()
    if not valid_username(name):
        raise ValueError("无效用户名")
    return USER_MATERIALS_ROOT / name


# 针对现有卡片和常见概念补检索词。未收录的新卡片会退回使用标题、缩写和定义里的词。
CARD_KEYWORDS: dict[str, list[str]] = {
    "ADT治疗": ["雄激素剥夺", "ADT", "去势治疗", "GnRH", "内分泌治疗"],
    "Gleason评分": ["Gleason", "ISUP", "分级分组", "主要+次要", "主要模式", "次要模式"],
    "PSA灰区": ["灰区", "PSAD", "PSA密度", "4~10", "4～10", "fPSA/tPSA", "游离PSA"],
    "PSA筛查": ["PSA筛查", "血清PSA", "筛查", "前列腺特异性抗原", "PSA检测"],
    "前列腺穿刺活检": ["穿刺活检", "前列腺穿刺", "穿刺指征", "穿刺路径", "活检"],
    "危险分层": ["危险分层", "风险分层", "危险度", "高危", "极高危", "预后分组"],
    "DRE": ["DRE", "直肠指检", "直肠指诊"],
    "ECOG评分": ["ECOG", "体能状态", "活动能力"],
    "PSA": ["PSA", "前列腺特异性抗原"],
    "Ann Arbor分期": ["Ann Arbor", "Cotswords", "分期", "受累区域", "横膈"],
    "B症状": ["B症状", "B组症状", "发热", "盗汗", "体重下降", "体重减轻"],
    "DLBCL诊断": ["活检", "病理检查", "免疫组化", "确诊", "组织学"],
    "GCB亚型": ["GCB", "non-GCB", "nonGCB", "生发中心", "免疫组化分型"],
    "IPI评分": ["IPI", "国际预后指数", "预后不良因素", "aaIPI"],
    "LDH": ["LDH", "乳酸脱氢酶", "正常值上限", "预后"],
    "R-CHOP21方案": ["R-CHOP21", "R-CHOP", "CHOP", "利妥昔单抗", "一线治疗"],
    "免疫组化套餐": ["CD20", "CD3", "CD5", "CD10", "BCL-2", "BCL-6", "BCL6", "GCET1", "FOXP", "MUM1", "Ki-67", "CD21", "免疫组化"],
    "CURB-65评分": ["CURB-65", "CURB⁃65", "CURB 65", "CURB-65评分"],
    "PSI分级": ["PSI", "肺炎严重指数"],
    "中医证候分型（3类8证）": ["3类8个证型", "证候诊断标准", "风热袭肺", "痰热壅肺", "3类8证"],
    "中西医结合治疗策略": ["单用中医", "单用中医药", "中西医结合", "联合治疗", "扶正为主", "推荐意见"],
    "社区获得性肺炎临床诊断标准": ["诊断标准", "浸润影", "临床诊断", "可确定诊断", "肺炎相关表现"],
    "社区获得性肺炎诊断标准": ["诊断标准", "浸润影", "临床诊断", "可确定诊断", "肺炎临床表现"],
    "穴位贴敷疗法": ["穴位贴敷", "穴位敷贴", "肺俞", "10天为1个疗程"],
    "重症CAP主要标准与次要标准": ["主要标准", "次要标准", "重症社区获得性肺炎诊断标准", "机械通气", "感染性休克"],
    "重症肺炎诊断标准": ["重症社区获得性肺炎诊断标准", "主要标准", "次要标准", "机械通气", "感染性休克"],
    "中医单用条件": ["单用中医", "单用中医药", "无脓毒症", "0～1分", "Ⅰ～Ⅲ级"],
    "中医证型": ["3类8个证型", "证候诊断标准", "风热袭肺证", "痰热壅肺证"],
}


def readable_text(text: str) -> str:
    """合并 PDF 抽出的零散换行，去掉中文字符之间多余空格，便于阅读和让模型抄录。"""
    text = (text or "").replace("\u00a0", " ").replace("\u3000", " ")
    text = re.sub(r"\s+", " ", text).strip()
    cjk = r"\u4e00-\u9fff（）()，。；：、！？《》“”‘’"
    previous = None
    while previous != text:
        previous = text
        text = re.sub(rf"(?<=[{cjk}])\s+(?=[{cjk}])", "", text)
    return text


def _guideline_meta(path: Path, raw_text: str) -> dict:
    stem = path.stem
    if "前列腺癌" in stem and "2026" in stem:
        title = "中国恶性肿瘤整合诊治指南：前列腺癌（2026年版）"
        edition = "2026年版"
    elif "弥漫大B细胞淋巴瘤" in stem:
        title = "中国弥漫大B细胞淋巴瘤诊断与治疗指南（2013年版）"
        edition = "2013年版"
    elif "社区获得性肺炎中西医结合诊疗指南" in stem:
        title = "社区获得性肺炎中西医结合诊疗指南"
        edition = "2025年发表（中国循证医学杂志）"
    else:
        title = re.sub(r"[_]+", " ", stem).replace(" 全文", "").strip()
        year = re.search(r"(?:19|20)\d{2}", stem)
        edition = f"{year.group(0)}年版" if year else ""
    return {"title": title, "edition": edition, "filename": path.name}


def discover_guidelines(disease: str, user: str | None = None) -> list[dict]:
    """读取归属于该病种的已归档 txt 指南，按内容去重。

    传入 user 时优先包含该用户自己的指南，同时保留平台内置的只读参考指南。
    """
    found = []
    seen = set()
    roots = [user_materials_root(user)] if user else []
    roots.append(MATERIALS_ROOT)
    for root in roots:
        if not root.exists():
            continue
        for path in sorted(root.rglob("*.txt")):
            if path.parent.name != "指南" or path.parent.parent.name != disease:
                continue
            try:
                raw = path.read_text(encoding="utf-8")
            except Exception:
                continue
            fingerprint = hashlib.sha256(raw.encode("utf-8")).hexdigest()
            if fingerprint in seen or len(raw.strip()) < 200:
                continue
            seen.add(fingerprint)
            found.append({**_guideline_meta(path, raw), "text": raw, "readable": readable_text(raw)})
    return found


def guides_from_full_text(full_text: str) -> list[dict]:
    """新上传指南尚未归档/落盘时，直接用 library 拼好的全文供自动补出处使用。"""
    guides = []
    for name, body in split_guideline_sources(full_text):
        title = re.sub(r"[_]+", " ", name).replace(" 全文", "").strip()
        year = re.search(r"(?:19|20)\d{2}", title)
        guides.append(
            {
                "title": title,
                "edition": f"{year.group(0)}年版" if year else "",
                "filename": name,
                "text": body,
                "readable": readable_text(body),
            }
        )
    return guides


def keywords_for_card(card: dict) -> list[str]:
    name = str(card.get("name") or "").strip()
    keywords = list(CARD_KEYWORDS.get(name, []))
    if not keywords:
        joined = " ".join(str(card.get(key, "")) for key in ("name", "title", "定义", "病理生理"))
        keywords.extend(re.findall(r"[A-Za-z][A-Za-z0-9+/\-]{1,}", joined))
        stop_grams = {
            "评分", "治疗", "策略", "分级", "方案", "临床", "患者", "用于", "包括", "相关", "主要",
            "评估", "诊断", "标准", "管理", "原则", "鉴别", "检查", "药物", "表现", "要点", "指标",
            "意义", "如何", "记录", "定义", "正常", "异常", "疾病", "疾病诊断", "药物治疗",
        }
        # 新病种的卡片名/标题没有人工同义词表时，用名称本身及其中文 n-gram 做通用检索词。
        for label in (name, str(card.get("title") or "")):
            for run in re.findall(r"[\u4e00-\u9fff]{2,}", label):
                if len(run) <= 12:
                    keywords.append(run)
                for size in range(min(6, len(run)), 1, -1):
                    for start in range(0, len(run) - size + 1):
                        gram = run[start : start + size]
                        if gram not in stop_grams:
                            keywords.append(gram)
        if len(name) >= 3:
            keywords.append(name)
    result = []
    seen = set()
    for keyword in sorted(keywords, key=len, reverse=True):
        keyword = keyword.strip()
        if keyword and keyword.lower() not in seen:
            seen.add(keyword.lower())
            result.append(keyword)
    return result


def _candidate_windows(card: dict, guidelines: list[dict], max_windows: int = 10) -> list[dict]:
    """围绕命中的关键词截取上下文窗口，按关键词覆盖与参考文献噪声排序。"""
    keywords = keywords_for_card(card)
    candidates: dict[tuple, dict] = {}
    for guide_index, guide in enumerate(guidelines):
        text = guide["readable"]
        lower = text.lower()
        frequencies = {}
        for keyword in keywords:
            positions = [m.start() for m in re.finditer(re.escape(keyword.lower()), lower)]
            frequencies[keyword] = len(positions)
            if not positions:
                continue
            # 常见词会命中很多位置；按位置采样，最多取 24 个，避免被同一段淹没。
            if len(positions) > 24:
                step = max(1, len(positions) // 24)
                positions = positions[::step][:24]
            weight = 1.0 + 1.0 / (1.0 + math.log1p(max(1, len(positions))))
            for position in positions:
                start = max(0, position - 190)
                end = min(len(text), position + 420)
                key = (guide_index, start // 90)
                if key not in candidates:
                    snippet = text[start:end].strip()
                    candidates[key] = {
                        "guide_index": guide_index,
                        "start": start,
                        "text": snippet,
                        "score": 0.0,
                    }
                candidates[key]["score"] += weight
        for candidate in list(candidates.values()):
            if candidate["guide_index"] != guide_index:
                continue
            window_lower = candidate["text"].lower()
            distinct_bonus = sum(0.4 for kw in keywords if kw.lower() in window_lower)
            candidate["score"] += distinct_bonus
            reference_hits = len(re.findall(r"\[\d+(?:[-–,，]\d+)*\]|et al|doi", candidate["text"], re.I))
            if reference_hits >= 3 or "et al" in window_lower or "doi" in window_lower:
                candidate["score"] -= 5.0
            # 只要命中一个关键词即可；长关键词/名称命中更有价值。
            if str(card.get("name") or "").lower() in window_lower:
                candidate["score"] += 1.5
    ranked = sorted(candidates.values(), key=lambda row: (-row["score"], row["guide_index"], row["start"]))
    selected = []
    occupied: dict[int, list[tuple[int, int]]] = {}
    for row in ranked:
        if row["score"] <= 0:
            continue
        intervals = occupied.setdefault(row["guide_index"], [])
        if any(abs(row["start"] - old) < 180 for old in intervals):
            continue
        selected.append(row)
        intervals.append(row["start"])
        if len(selected) >= max_windows:
            break
    return selected


def _card_view(card: dict) -> dict:
    keys = ("name", "title", "定义", "要点", "病理生理", "阈值", "正常值", "临床意义", "易错点")
    view = {}
    for key in keys:
        value = card.get(key)
        if value:
            view[key] = value
    return view


def _build_messages(card: dict, guides: list[dict], windows: list[dict]) -> list[dict]:
    card_json = json.dumps(_card_view(card), ensure_ascii=False)
    blocks = []
    for index, window in enumerate(windows, 1):
        guide = guides[window["guide_index"]]
        blocks.append(f"[片段{index}] 来源：{guide['title']}（{guide['edition']}）\n{window['text']}")
    candidate_text = "\n\n".join(blocks)
    system = (
        "你是循证医学证据核对助手。你的唯一任务是从用户给出的候选原文片段中，为一张知识卡挑选最能直接支持其核心内容的原文。"
        "规则：只能逐字复制候选片段中连续存在的一段原句，不能改写、概括、省略、拼接，不能使用候选之外的知识；"
        "不要加省略号或引号；可以连续摘录相邻的两三句（中间不能跳过任何字），总长约30～220字。"
        "优先选明确写出卡片的核心定义、诊断标准、关键阈值、推荐或主要临床意义的原文；"
        "如果原句只顺带出现一个词，或只能支持卡片里的一条易错点/背景举例，不能算支持整张核心卡，应继续寻找其他候选。"
        "如果候选中没有一句能直接支持这张卡的核心内容，必须返回 found=false，绝不能硬配或编造。"
        "只输出合法 JSON，不要 markdown 代码围栏："
        '{"found": true, "source_id": 1, "quote": "从片段1逐字复制的原文", "support": "用一句话说明这句原文支持卡片的哪部分内容"}'
        "；没有合适原文时输出 {\"found\": false}。"
    )
    user = f"知识卡：\n{card_json}\n\n候选原文片段（只能从中复制）：\n{candidate_text}"
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def find_source_for_card(card: dict, guides: list[dict], api_key: str, max_windows: int = 10) -> dict:
    """返回 {"card": name, "source": {...}|None, "reason": ...}。不修改 card。"""
    name = card.get("name", "")
    if not guides:
        return {"card": name, "source": None, "reason": "没有可检索的已归档指南"}
    windows = _candidate_windows(card, guides, max_windows=max_windows)
    if not windows:
        return {"card": name, "source": None, "reason": "未检索到相关候选片段"}
    messages = _build_messages(card, guides, windows)
    try:
        raw = llm.chat(messages, temperature=0, max_tokens=1200, api_key=api_key)
        answer = llm.extract_json(raw)
    except Exception as exc:
        return {"card": name, "source": None, "reason": f"模型调用失败：{type(exc).__name__}: {str(exc)[:120]}"}
    if not answer.get("found"):
        return {"card": name, "source": None, "reason": "模型判断候选原文不足以直接支持该卡"}
    try:
        source_id = int(answer.get("source_id"))
        window = windows[source_id - 1]
    except Exception:
        return {"card": name, "source": None, "reason": "模型返回的片段编号无效"}
    quote = str(answer.get("quote") or "").strip().strip("“”\"'")
    guide = guides[window["guide_index"]]
    quote_key = match_key(quote)
    original_key = match_key(guide["readable"])
    if len(quote_key) < 12 or quote_key not in original_key:
        return {"card": name, "source": None, "reason": "模型所选句子未能在上传原文中逐字命中，已丢弃"}
    proposed_locator = str(answer.get("locator") or "").strip()[:120]
    source = normalize_source(
        {
            "guideline": guide["title"],
            "edition": guide["edition"],
            "locator": proposed_locator if locator_is_verified(proposed_locator, guide["readable"]) else "",
            "quote": re.sub(r"\s+", " ", quote).strip(),
            "url": "",
            "quote_matched": True,
        }
    )
    return {"card": name, "source": source, "support": str(answer.get("support") or "").strip()[:300], "reason": "原文逐字命中"}


def enrich_cards_with_sources(cards: list[dict], guides: list[dict], api_key: str, max_windows: int = 10, on_progress=None) -> tuple[list[dict], list[dict]]:
    """给还不带出处的卡片逐张检索。返回（更新后的卡片副本，逐卡报告）。

    已有有效出处的卡不会被覆盖。source 对象追加 `support` 仅用于审核提示。
    """
    import copy

    updated = copy.deepcopy(cards)
    reports = []
    total = len(updated)
    for index, card in enumerate(updated):
        if card.get("evidence_type") == "general_knowledge" and not valid_sources(card):
            reports.append({"card": card.get("name", ""), "status": "kept", "reason": "通用医学知识卡，不强制指南引文"})
            if on_progress:
                on_progress(index + 1, total, card.get("name", ""), "通用知识卡，跳过")
            continue
        if valid_sources(card):
            reports.append({"card": card.get("name", ""), "status": "kept", "reason": "已有出处，保持不变"})
            if on_progress:
                on_progress(index + 1, total, card.get("name", ""), "已有出处")
            continue
        result = find_source_for_card(card, guides, api_key, max_windows=max_windows)
        if result.get("source"):
            source = result["source"]
            if result.get("support"):
                source["support"] = result["support"]
            card["sources"] = [source]
            reports.append({"card": card.get("name", ""), "status": "found", "source": source, "reason": result["reason"]})
            status_label = "已找到并核对原文"
        else:
            reports.append({"card": card.get("name", ""), "status": "not_found", "reason": result["reason"]})
            status_label = "未找到可直接引用的原文"
        if on_progress:
            on_progress(index + 1, total, card.get("name", ""), status_label)
    return updated, reports


def format_backfill_report(reports: list[dict]) -> str:
    lines = []
    for report in reports:
        icon = {"found": "✅", "kept": "保留", "not_found": "⚠️"}.get(report["status"], "·")
        line = f"{icon} {report['card']}：{report['reason']}"
        if report.get("source"):
            line += f"｜{report['source'].get('guideline', '')}：{report['source'].get('quote', '')[:90]}"
        lines.append(line)
    return "\n".join(lines)
