# -*- coding: utf-8 -*-
"""知识图谱结构校验：在审核采纳前拦截常见问题。"""

import re

from src.provenance import assess_trust, normalize_sources, publish_blockers, source_is_complete


CONCEPT_CATEGORY_KEYWORDS = {
    "治疗/方法": ["治疗", "手术", "放疗", "化疗", "药物"],
    "疾病状态/分级": ["抵抗", "敏感", "状态", "分期", "分级", "危险分层", "分组"],
    "标志物/评分": ["PSA", "抗原", "标志物", "评分", "指数", "IPI", "CURB"],
}


def validate_kg(data: dict) -> dict:
    issues = []
    warnings = []
    cards = data.get("cards", [])
    card_names = {card.get("name") for card in cards}
    framework = data.get("record_framework", {})

    if not cards:
        issues.append("没有任何概念卡片")
    if not framework.get("template_type"):
        warnings.append("病历框架未标注模板类型（建议为“住院大病历”）")

    section_names = {section.get("name") for section in framework.get("sections", [])}
    known_fields = {
        (section.get("name"), item.get("field"))
        for section in framework.get("sections", [])
        for item in section.get("items", [])
    }
    illness_required = {"发病情况", "主要症状特点及发展变化", "伴随症状及与主症关系"}
    illness_present = {
        item.get("field")
        for section in framework.get("sections", [])
        if section.get("name") == "现病史"
        for item in section.get("items", [])
    }
    for field in sorted(illness_required):
        if field not in illness_present:
            issues.append(f"现病史缺少基本要素「{field}」")

    for card in cards:
        name = card.get("name", "未命名卡片")
        if not card.get("title"):
            issues.append(f"卡片「{name}」缺少大标题 title")
        if not str(card.get("定义", "")).strip():
            issues.append(f"卡片「{name}」缺少定义")
        sources = normalize_sources(card.get("sources", []))
        if (
            card.get("status") == "已审定"
            and card.get("evidence_type") != "general_knowledge"
            and not any(source_is_complete(source) for source in sources)
        ):
            issues.append(f"卡片「{name}」已标记为已审定，但没有可定位的指南出处")

    for section in framework.get("sections", []):
        for item in section.get("items", []):
            ref = item.get("card")
            if ref and ref not in card_names:
                issues.append(f"问诊项「{item.get('field')}」引用了不存在的卡片「{ref}」")
            if not item.get("reason"):
                warnings.append(f"问诊项「{item.get('field')}」缺少「为什么问」说明")
            if not ref and re.search(r"[A-Za-z][A-Za-z0-9/+\-]*", f"{item.get('field', '')} {item.get('question', '')}"):
                warnings.append(f"问诊项「{item.get('field')}」含有缩写/专业名词但未挂接知识卡片")
            if "required" not in item:
                warnings.append(f"问诊项「{item.get('field')}」未标记必填/选填")
            if not item.get("example"):
                warnings.append(f"问诊项「{item.get('field')}」缺少示例语句")
            condition = item.get("show_when")
            if condition and isinstance(condition, dict):
                ref = (condition.get("section"), condition.get("field"))
                if condition.get("section") not in section_names:
                    warnings.append(f"问诊项「{item.get('field')}」的显示条件引用了不存在的段落「{condition.get('section')}」")
                elif ref not in known_fields:
                    warnings.append(f"问诊项「{item.get('field')}」的显示条件引用了不存在的字段「{condition.get('field')}」")

    for card in cards:
        name = card.get("name", "")
        if any(sep in name for sep in ["与", "及", "或", "／"]):
            warnings.append(f"卡片「{name}」疑似合并多个概念（名字含连接词），建议拆分为多张卡")
        categories = [
            category
            for category, keywords in CONCEPT_CATEGORY_KEYWORDS.items()
            if any(keyword in name for keyword in keywords)
        ]
        if len(categories) >= 2:
            warnings.append(f"卡片「{name}」疑似混合多个概念类别（{'、'.join(categories)}），建议拆分为多张卡")

    trust = assess_trust(data)
    blockers = publish_blockers(data)
    if trust["cards"] and trust["cards_with_evidence"] < trust["cards"]:
        warnings.append(
            f"有 {trust['cards'] - trust['cards_with_evidence']} 张卡片尚无完整出处；"
            "它们可以是待核验草稿，但不能作为已审定共享内容"
        )
    return {
        "ok": not issues,
        "publishable": not issues and not blockers,
        "issues": issues,
        "warnings": warnings,
        "card_count": len(cards),
        "trust": trust,
        "publish_blockers": blockers,
    }
