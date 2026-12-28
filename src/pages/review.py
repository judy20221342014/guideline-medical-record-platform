# -*- coding: utf-8 -*-
import copy
import sys
from pathlib import Path

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src import auth, kg, llm, provenance, source_finder, template_quality, ui
from src.kg_validate import validate_kg
from src.onboarding import section_header


identity = auth.require_role("reviewer", "进入审核发布或发布共享模板")
reviewer = identity["username"]

ui.page_header(
    "✅",
    "审核发布",
    "核对知识卡、补齐指南原文出处，再由审核人发布；出处不完整的卡片不能标记为已审定。",
)

CARD_TEXT_FIELDS = ["定义", "病理生理", "方式", "标准", "正常值", "阈值", "临床意义", "评分方法", "结果解读", "如何记录", "监测", "易错点", "示例"]
SOURCE_HELP = "每行一条：来源名称 | 版本/年份 | 章节/页码/条目 | 原文摘录 | 可选原文链接"


def _upgraded(data, disease):
    framework = template_quality.upgrade_framework(data.get("record_framework", {}), disease)
    cards = template_quality.ensure_concept_cards(
        framework, template_quality.upgrade_cards(data.get("cards", []), disease)
    )
    return {"disease_profile": data.get("disease_profile", {}), "record_framework": framework, "cards": cards}


def group_items(pairs):
    grouped = {}
    for section, field in pairs:
        grouped.setdefault(section, []).append(field)
    return grouped


def render_diff(diff, current_sections, old_sections, current_version, old_version):
    header_left, header_right = st.columns(2)
    header_left.markdown(f"**🟢 当前版本 v{current_version}**")
    header_right.markdown(f"**🔴 对比版本 v{old_version}**")

    added_by = group_items(diff["items_added"])
    removed_by = group_items(diff["items_removed"])

    def render_section(section):
        st.markdown(section_header(section), unsafe_allow_html=True)
        left, right = st.columns(2)
        left.markdown("、".join(added_by.get(section, [])) or "—")
        right.markdown("、".join(removed_by.get(section, [])) or "—")

    for section in current_sections:
        if section in old_sections:
            render_section(section)
    for section in current_sections:
        if section not in old_sections:
            render_section(section)
    for section in old_sections:
        if section not in current_sections:
            render_section(section)

    if diff.get("cards_added") or diff.get("cards_removed") or diff.get("cards_changed"):
        st.markdown("**知识卡片变化**")
        if diff.get("cards_added"):
            st.markdown("- 新增：" + "、".join(diff["cards_added"]))
        if diff.get("cards_removed"):
            st.markdown("- 删除：" + "、".join(diff["cards_removed"]))
        if diff.get("cards_changed"):
            st.markdown("- 内容改动：" + "、".join(diff["cards_changed"]))


def render_source_block(sources):
    for source in sources:
        st.markdown(f"**{provenance.source_citation(source)}**")
        st.markdown(f"> {source.get('quote', '')}")
        if source.get("support"):
            st.caption("对应内容：" + source["support"])
        if source.get("quote_matched"):
            st.caption("这条引文由 AI 提取时在上传原文中逐字命中；仍请人工确认上下文。")
        elif not provenance.source_is_complete(source):
            st.caption("出处尚不完整：" + provenance.source_incomplete_reason(source))


def render_card_editor(user, disease, cards):
    st.markdown("### 📝 知识卡片与原文出处")
    st.caption("一次编辑一张卡片。内容可以是草稿，但标记“已审定”前必须有来源名称、出处定位和原文摘录。")

    names = [card.get("name", "未命名") for card in cards]
    if not names:
        st.info("暂无卡片。")
        selected = None
        index = None
    else:
        selected = st.selectbox("选择要编辑的卡片", names, key="card_editor_select")
        index = names.index(selected)

    if index is not None:
        card = cards[index]
        current_sources = provenance.valid_sources(card)
        if current_sources:
            with st.expander("查看当前出处（核对原文）", expanded=False):
                render_source_block(current_sources)
        elif card.get("evidence_type") == "general_knowledge":
            st.info("这张卡标记为“通用医学知识”：当前归档指南没有可直接引用的原文。它不能伪装成指南推荐，但仍可由审核人确认后纳入。")
        else:
            st.warning("这张卡还没有完整出处。可先保存为“草稿”，补齐原文出处后再标记为“已审定”。")
        with st.form("card_edit_form"):
            name = st.text_input("卡片标识（内部名称）", card.get("name", ""))
            status = st.selectbox("状态", ["草稿", "已审定"], index=1 if card.get("status") == "已审定" else 0)
            evidence_type = st.selectbox(
                "证据类型",
                ["指南原文", "通用医学知识（当前指南未直接覆盖）"],
                index=1 if card.get("evidence_type") == "general_knowledge" else 0,
                help="只有确实无法从当前归档指南逐字摘录时才选择通用医学知识；它不会计入指南出处覆盖。",
            )
            title = st.text_input("大标题", card.get("title", ""))
            values = {}
            for field in CARD_TEXT_FIELDS:
                values[field] = st.text_area(field, card.get(field, ""), height=70)
            points_lines = "\n".join(card.get("要点", [])) if isinstance(card.get("要点"), list) else card.get("要点", "")
            points = st.text_area("要点（每行一条）", points_lines, height=120)
            detail_lines = "\n".join(card.get("评分细则", [])) if isinstance(card.get("评分细则"), list) else card.get("评分细则", "")
            detail = st.text_area("评分细则（每行一条）", detail_lines, height=100)
            related = "、".join(card.get("关联", [])) if isinstance(card.get("关联"), list) else card.get("关联", "")
            related = st.text_input("关联（顿号分隔）", related)
            sources_text = st.text_area(
                "指南原文出处",
                value=provenance.format_sources_text(current_sources),
                height=150,
                help=SOURCE_HELP,
            )
            st.caption(SOURCE_HELP + "。没有出处就保持为空，不要编造指南名或引文。")
            save_clicked = st.form_submit_button("保存这张卡片", type="primary", use_container_width=True)
            delete_clicked = st.form_submit_button("删除这张卡片", use_container_width=True)

        if save_clicked:
            parsed_sources, source_errors = provenance.parse_sources_text(sources_text)
            if source_errors:
                st.error("出处格式有误，尚未保存：" + "；".join(source_errors))
            elif (
                status == "已审定"
                and evidence_type == "指南原文"
                and not any(provenance.source_is_complete(source) for source in parsed_sources)
            ):
                st.error("标记为“已审定”前，请补全至少一条有来源名称、版本/年份或定位、以及原文摘录的出处。")
            else:
                new_card = {"name": name, "status": status, "title": title}
                if evidence_type != "指南原文":
                    new_card["evidence_type"] = "general_knowledge"
                for field, value in values.items():
                    if value.strip():
                        new_card[field] = value.strip()
                if points.strip():
                    new_card["要点"] = [line.strip() for line in points.splitlines() if line.strip()]
                if detail.strip():
                    new_card["评分细则"] = [line.strip() for line in detail.splitlines() if line.strip()]
                if related.strip():
                    new_card["关联"] = [part.strip() for part in related.replace("，", "、").split("、") if part.strip()]
                if parsed_sources:
                    new_card["sources"] = parsed_sources
                updated = list(cards)
                updated[index] = new_card
                kg.write_draft_cards(user, disease, updated)
                st.rerun()

        if delete_clicked:
            updated = [card for i, card in enumerate(cards) if i != index]
            kg.write_draft_cards(user, disease, updated)
            st.rerun()

    with st.expander("新增卡片", expanded=False):
        new_name = st.text_input("新卡片名", key="new_card_name")
        if st.button("新增卡片", use_container_width=True):
            if new_name.strip():
                kg.add_draft_card(user, disease, new_name.strip())
                st.rerun()


def render_item_editor(user, disease, framework, cards):
    st.markdown("---")
    st.markdown("### 🔎 问诊项出处与学习挂接")
    st.caption("有直接原文的项可以单独注明；没有直接原文的项，请关联一张已注明出处的知识卡。没有依据的字段仍可作为通用病历框架保留，但不会计入可溯源覆盖。")
    choices = []
    for section_index, section in enumerate(framework.get("sections", [])):
        for item_index, item in enumerate(section.get("items", [])):
            choices.append((section_index, item_index, section["name"], item))
    if not choices:
        st.caption("暂无可编辑的问诊项。")
        return
    labels = [f"{section_name} · {item.get('question') or item.get('field')}" for _, _, section_name, item in choices]
    chosen_label = st.selectbox("选择要补充依据的问诊项", labels, key="item_editor_select")
    section_index, item_index, section_name, item = choices[labels.index(chosen_label)]
    card_options = ["（不挂接知识卡）"] + [card.get("name", "未命名") for card in cards]
    current_card = item.get("card") or ""
    card_index = card_options.index(current_card) if current_card in card_options else 0
    with st.form("item_source_form"):
        st.markdown(f"**问诊项**：{section_name} · {item.get('question') or item.get('field')}")
        reason = st.text_area("为什么问这个（填写时显示在学一学里）", item.get("reason", ""), height=75)
        card_choice = st.selectbox("关联知识卡", card_options, index=card_index)
        item_sources_text = st.text_area(
            "本问诊项的直接指南出处",
            value=provenance.format_sources_text(provenance.valid_sources(item)),
            height=120,
            help=SOURCE_HELP,
        )
        st.caption(SOURCE_HELP + "。来源名称和原文摘录必填；版本/年份与定位至少填一个。")
        save_item = st.form_submit_button("保存本问诊项的依据", type="primary", use_container_width=True)
    if save_item:
        parsed, errors = provenance.parse_sources_text(item_sources_text)
        if errors:
            st.error("出处格式有误，尚未保存：" + "；".join(errors))
        else:
            updated_framework = copy.deepcopy(framework)
            target = updated_framework["sections"][section_index]["items"][item_index]
            target["reason"] = reason.strip()
            if card_choice == "（不挂接知识卡）":
                target.pop("card", None)
            else:
                target["card"] = card_choice
            if parsed:
                target["sources"] = parsed
            else:
                target.pop("sources", None)
            kg.write_draft_framework(user, disease, updated_framework)
            st.rerun()


def _shared_quality(name):
    raw = kg.load_shared(name)
    normalized = _upgraded(raw, name)
    return provenance.assess_trust(normalized)


shared_diseases = kg.list_shared_diseases()

st.markdown("### 共享库现状")
if shared_diseases:
    for shared_name in shared_diseases:
        meta = kg.shared_meta(shared_name)
        trust = _shared_quality(shared_name)
        summary = f"已核对原文出处 {trust['complete_cards']} 张知识卡"
        if trust["general_cards"]:
            summary += f" · 通用医学知识卡 {trust['general_cards']} 张"
        missing_cards = trust["cards"] - trust["cards_with_evidence"]
        if missing_cards:
            summary += f" · 待补出处 {missing_cards} 张"
        if trust["approved_cards"] == trust["cards"] and trust["cards_with_evidence"] == trust["cards"]:
            st.success(f"{shared_name} v{meta.get('version', '')} · 审核人：{meta.get('reviewer', '')} · {summary}")
        else:
            if trust["cards_with_evidence"] == trust["cards"]:
                st.info(
                    f"{shared_name} v{meta.get('version', '')} · 共享版 · {summary} · "
                    f"审核人：{meta.get('reviewer', '')}（逐张审定状态见审核页）"
                )
            else:
                st.warning(
                    f"{shared_name} v{meta.get('version', '')} · 已发布（历史内容待复核） · "
                    f"审核人：{meta.get('reviewer', '')} · {summary}"
                )
else:
    st.info("共享库暂无内容。")

st.markdown("### 工作区草稿")
drafts = kg.list_drafts()
if not drafts:
    st.info("暂无草稿。请先在「资料库」上传指南并让 AI 通读，或从共享库复制。")
    empty_left, empty_right = st.columns(2)
    if empty_left.button("去资料库上传指南", type="primary", use_container_width=True):
        st.switch_page("src/pages/library.py")
    if empty_right.button("去模板生成", use_container_width=True):
        st.switch_page("src/pages/generator.py")
    st.stop()

options = [f"{d['user']} / {d['disease']}" for d in drafts]
choice = st.selectbox("选择草稿", options, key="draft_choice")
draft = drafts[options.index(choice)]
user, disease = draft["user"], draft["disease"]

data = _upgraded(kg.load_draft(user, disease), disease)
profile = data.get("disease_profile", {})
framework = data.get("record_framework", {})
cards = data.get("cards", [])
validation = validate_kg(data)
trust = validation["trust"]

tab_overview, tab_cards, tab_history, tab_publish = st.tabs(
    ["校验概览", "知识卡片与出处", "共享库与历史", "发布到共享库"]
)

with tab_overview:
    st.markdown(f"**作者**：{user} · **病种**：{disease} · **状态**：{draft['meta'].get('status', '草稿')}")
    st.info(profile.get("overview", "暂无概述。"))
    st.markdown("#### 可核验度")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("已审定卡片", f"{trust['approved_cards']}/{trust['cards']}")
    m2.metric("有出处卡片", f"{trust['complete_cards']}/{trust['cards']}")
    m3.metric("直接关联指南的问诊项", f"{trust['locatable_items']} 项")
    m4.metric("发布前检查", "通过" if validation["publishable"] else "待完善")
    st.caption("“直接关联指南的问诊项” = 问诊项本身注明出处，或它关联的知识卡有完整出处。其余多为通用病史、查体等病历框架字段，不逐一贴指南引文，也不按缺失反复提示。")
    if trust["general_cards"]:
        st.caption(f"另有 {trust['general_cards']} 张通用医学知识卡：当前指南原文未直接覆盖，不计入指南出处，也不会被伪装成指南推荐。")
    st.markdown("#### 自动补出处")
    st.caption("从该病种已归档的指南中检索候选原文，由 AI 择句，再由程序逐字核对。只补尚无出处且未标记为通用知识的卡片，不覆盖已有出处。")
    pending_cards = [
        card for card in cards
        if not provenance.valid_sources(card) and card.get("evidence_type") != "general_knowledge"
    ]
    if pending_cards:
        if st.button(f"🔍 从已归档指南自动为 {len(pending_cards)} 张卡找原文出处", type="primary", key="auto_source_button"):
            api_key = llm.load_api_key(reviewer)
            guides = source_finder.discover_guidelines(disease, user=user)
            if not api_key:
                st.error("当前账号还没有可用的 DeepSeek Key。请先到「设置」填写并保存自己的 Key；管理员也可配置服务器公共 Key 作为兜底。")
            elif not guides:
                st.error("这个病种没有找到已归档的指南 txt。请让作者先在自己的资料库上传指南，或使用平台参考指南。")
            else:
                with st.status("正在从已归档指南自动检索并核对原文出处…", expanded=True) as auto_status:
                    auto_progress = st.progress(0)

                    def _on_auto_progress(current, total, name, label):
                        auto_progress.progress(current / max(total, 1))
                        auto_status.write(f"{current}/{total} · {name} · {label}")

                    updated_cards, auto_reports = source_finder.enrich_cards_with_sources(
                        cards, guides, api_key, max_windows=10, on_progress=_on_auto_progress
                    )
                    kg.write_draft_cards(user, disease, updated_cards)
                    st.session_state["auto_source_reports"] = auto_reports
                    auto_status.update(label="自动补出处完成，已写入当前工作区草稿", state="complete", expanded=False)
                st.rerun()
    else:
        st.success("所有知识卡都已有原文出处，或已明确标为通用医学知识。")

    auto_reports = st.session_state.pop("auto_source_reports", None)
    if auto_reports:
        found_count = sum(1 for report in auto_reports if report["status"] == "found")
        missed = [report for report in auto_reports if report["status"] == "not_found"]
        st.success(f"本次自动补出处完成：新找到并逐字核对 {found_count} 张；已有出处/通用知识卡保持不变。")
        if missed:
            st.warning("以下卡片没有找到能直接支持核心内容的原文，未强行匹配：" + "、".join(report["card"] for report in missed))
        with st.expander("查看本次逐卡检索结果", expanded=False):
            for report in auto_reports:
                if report["status"] == "found":
                    source = report["source"]
                    st.markdown(f"- ✅ **{report['card']}**：{provenance.source_citation(source)}")
                    st.caption(source.get("quote", ""))
                elif report["status"] == "not_found":
                    st.markdown(f"- ⚠️ **{report['card']}**：{report['reason']}")
    if trust["missing_item_names"]:
        with st.expander(f"查看尚无依据的问诊项（{len(trust['missing_item_names'])}）", expanded=False):
            for name in trust["missing_item_names"]:
                st.markdown(f"- {name}")
    if validation["publish_blockers"]:
        st.warning("发布前还需完成：\n" + "\n".join(f"- {item}" for item in validation["publish_blockers"]))
    if validation["issues"]:
        st.error("存在必须修复的问题：")
        for issue in validation["issues"]:
            st.markdown(f"- {issue}")
    if validation["warnings"]:
        st.info("提示：")
        for warning in validation["warnings"]:
            st.markdown(f"- {warning}")

with tab_cards:
    render_card_editor(user, disease, cards)
    render_item_editor(user, disease, framework, cards)

with tab_history:
    st.markdown("### 共享库与历史版本")
    if shared_diseases:
        hist_disease = st.selectbox("选择病种", shared_diseases, key="hist_disease")
        versions = kg.list_history(hist_disease)
        if versions:
            chosen = st.selectbox("选择版本", versions, key="hist_version")
            history = kg.load_history(hist_disease, chosen)
            meta = history.get("meta", {})
            st.markdown(f"**{chosen}** · 审核人：{meta.get('reviewer', '')} · 时间：{meta.get('promoted_at', '')}")
            diff = kg.diff_kg(history, kg.load_shared(hist_disease))
            if any(diff.values()):
                showing = st.session_state.get("show_diff") == chosen
                label = "收起对比" if showing else "查看与当前版本的差异"
                if st.button(label, key=f"diff_btn_{chosen}", use_container_width=True):
                    st.session_state["show_diff"] = None if showing else chosen
                    st.rerun()
                if showing:
                    current_sections = [s.get("name", "") for s in kg.load_shared(hist_disease)["record_framework"].get("sections", [])]
                    old_sections = [s.get("name", "") for s in history.get("record_framework", {}).get("sections", [])]
                    current_version = kg.shared_meta(hist_disease).get("version", "")
                    render_diff(diff, current_sections, old_sections, current_version, chosen)
            else:
                st.caption("该历史版本与当前版本内容一致。")
        else:
            st.caption("暂无历史版本（内容有变化并发布时自动存档上一版，最多保留 5 个）。")
    else:
        st.caption("共享库暂无内容。")

    st.markdown("### 从共享库复制到工作区（用于修改）")
    copy_disease = st.selectbox("选择要复制的病种", shared_diseases or ["（无）"], key="copy_disease")
    if st.button("复制到我的工作区", use_container_width=True):
        if copy_disease != "（无）":
            kg.copy_shared_to_draft(reviewer, copy_disease)
            st.success(f"已复制「{copy_disease}」到工作区，可在上方选择草稿进行修改。")
            st.rerun()

with tab_publish:
    st.markdown("### 发布到共享库")
    st.caption("发布后模板生成页的「共享版（当前发布）」会更新。旧版本会进入历史，不会丢失。")
    st.markdown(
        f"发布对象：**{user} / {disease}** · 操作人：**{reviewer}**  \n"
        f"卡片审定 {trust['approved_cards']}/{trust['cards']} · 有出处卡片 {trust['complete_cards']}/{trust['cards']} · "
        f"通用知识卡 {trust['general_cards']} · 直接关联指南的问诊项 {trust['locatable_items']} 项"
    )
    if user == reviewer:
        st.caption("提示：当前草稿作者与发布操作人是同一账号，属于自审；正式教学团队建议由另一位审核人复核。")
    if validation["publish_blockers"]:
        st.error("暂时不能发布：\n" + "\n".join(f"- {item}" for item in validation["publish_blockers"]))
    if validation["issues"]:
        for issue in validation["issues"]:
            st.error(issue)
    if validation["publishable"]:
        st.success("硬性校验与卡片出处检查已通过。")
    bump_choice = st.radio(
        "本次更新类型",
        ["次版本（只改卡片等小修）", "主版本（新增指南 / 大调整）"],
        horizontal=True,
        key="bump_choice",
    )
    bump = "minor" if bump_choice.startswith("次版本") else "major"
    confirmed = st.checkbox(
        "我已核对卡片内容、原文出处和本次变更，确认由我负责发布到共享库",
        key="publish_confirmed",
        disabled=not validation["publishable"],
    )
    if st.button(
        "确认发布到共享库",
        type="primary",
        use_container_width=True,
        disabled=not (validation["publishable"] and confirmed),
    ):
        try:
            version = kg.promote_draft(user, disease, reviewer, bump=bump)
            st.success(f"已发布为共享库 v{version}。")
            st.rerun()
        except Exception as exc:
            st.error(str(exc))
