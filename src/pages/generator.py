# -*- coding: utf-8 -*-
import html
import re
import sys
from pathlib import Path

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src import auth, departments, kg, provenance, template_quality, ui


COMPACT_UNITS = {"天", "岁", "次", "针", "分", "℃", "次/分"}
NARRATIVE_FIELDS = {"发病情况", "主要症状特点及发展变化", "伴随症状及与主症关系"}
PREVIEW_MODES = ["示例样稿", "我的草稿", "直接改草稿"]

ui.page_header(
    "🧩",
    "模板生成",
    "聚焦住院大病历：选科室、选病种，按段落填写；遇到不懂的指标，点右侧「学一学」就地弄明白。",
)

identity = auth.require_role("learner", "使用模板生成")
user = identity["username"]


def render_sources(sources):
    st.markdown("#### 📚 指南出处")
    for source in sources:
        st.markdown(f"**{provenance.source_citation(source)}**")
        st.markdown(f"> {source.get('quote', '')}")
        if source.get("support"):
            st.caption("对应内容：" + source["support"])
        if source.get("url"):
            st.markdown(f"[打开原文]({source['url']})")
        if source.get("quote_matched"):
            st.caption("AI 提取时已与上传原文逐字核对；审定时仍需人工确认上下文与适用条件。")
        elif not provenance.source_is_complete(source):
            reason = provenance.source_incomplete_reason(source)
            st.caption(f"出处信息还不完整，{reason}。")


def render_card(card, item=None):
    badge = "已审定" if card.get("status") == "已审定" else "草稿（待审定）"
    sources = provenance.valid_sources(card)
    direct_sources = provenance.valid_sources(item) if item else []
    general_card = card.get("evidence_type") == "general_knowledge" and not sources
    title = card.get("title") or card.get("name", "知识卡片")
    st.markdown(f"### {title}")
    if general_card:
        source_badge = "通用医学知识"
    elif any(provenance.source_is_complete(source) for source in sources):
        source_badge = "有原文出处"
    else:
        source_badge = "出处待补"
    st.caption(f"知识卡片 · `{badge}` · `{source_badge}`")
    if item and item.get("reason"):
        st.markdown(f"**为什么问这个**：{item['reason']}")
    for key in ["定义", "要点", "病理生理", "方式", "分类", "标准", "正常值", "阈值", "临床意义", "评分方法", "评分细则", "结果解读", "如何记录", "监测", "易错点", "示例"]:
        value = card.get(key)
        if not value:
            continue
        if isinstance(value, list):
            st.markdown(f"- **{key}**：")
            for item in value:
                st.markdown(f"  - {item}")
        else:
            st.markdown(f"- **{key}**：{value}")
    if card.get("关联"):
        st.caption("关联概念：" + "、".join(card["关联"]))
    if sources:
        render_sources(sources)
    elif direct_sources:
        render_sources(direct_sources)
    elif general_card:
        st.info("这是帮助理解的通用医学知识卡；当前上传的指南原文没有可直接引用的对应句，因此不标注指南出处。")
    else:
        st.warning("这张卡还没有绑定指南原文，只能作为待核验的学习草稿，不代表指南推荐。")
    if sources and direct_sources:
        st.markdown("#### 📌 本填写项的指南出处")
        render_sources(direct_sources)


def render_item_sources(item):
    question = item.get("question") or item.get("field") or ""
    st.markdown(f"### {question}")
    if item.get("reason"):
        st.markdown(f"**为什么问这个**：{item['reason']}")
    render_sources(provenance.valid_sources(item))


def render_widget(item, key, label_hidden=False):
    question = item.get("question") or item.get("field", "")
    widget_type = item.get("type", "text")
    visibility = "collapsed" if label_hidden else "visible"
    if widget_type == "yesno":
        return st.selectbox(question, ["", "有", "无", "不详"], key=key, label_visibility=visibility)
    if widget_type == "number":
        unit = item.get("unit", "")
        label = question
        if unit and unit not in label:
            label = f"{label}（{unit}）"
        step = 1 if unit in ("天", "岁", "次", "针") else 0.1
        return st.number_input(
            label,
            value=None,
            step=step,
            format="%.2f" if step < 1 else "%g",
            key=key,
            label_visibility=visibility,
        )
    if widget_type == "select":
        options = item.get("options", [])
        return st.selectbox(question, [""] + options, key=key, label_visibility=visibility)
    if widget_type == "multiselect":
        return st.multiselect(question, item.get("options", []), key=key, label_visibility=visibility)
    if widget_type == "textarea":
        return st.text_area(question, placeholder=item.get("placeholder", ""), key=key, label_visibility=visibility, height=120)
    return st.text_input(question, placeholder=item.get("placeholder", ""), key=key, label_visibility=visibility)


def question_title(question, reason, item):
    escaped_question = html.escape(question or "")
    escaped_reason = html.escape(reason or "暂无说明")
    if item.get("required") and item.get("show_when"):
        badge = '<span class="req-badge cond">条件必填</span>'
    elif item.get("required"):
        badge = '<span class="req-badge req">必填</span>'
    else:
        badge = '<span class="req-badge opt">选填</span>'
    return f'<span class="qtitle" data-tip="{escaped_reason}">{escaped_question}</span> {badge}'


def _widget_key(disease, section, field):
    return f"{disease}_{section}_{field}"


def _parse_number(text):
    match = re.search(r"[-+]?\d+(?:\.\d+)?", str(text or ""))
    return float(match.group()) if match else None


def _set_widget_state(key, item, value):
    widget_type = item.get("type")
    value = str(value or "").strip()
    if widget_type == "yesno":
        value = value.rstrip("。；;，,")
        if value in ("有", "无", "不详"):
            st.session_state[key] = value
        return
    if widget_type == "select":
        value = value.rstrip("。；;，,")
        if value in item.get("options", []):
            st.session_state[key] = value
        return
    if widget_type == "multiselect":
        options = item.get("options", [])
        parts = [part.strip().rstrip("。；;") for part in re.split(r"[、，,]", value) if part.strip()] if value else []
        st.session_state[key] = [part for part in parts if part in options]
        return
    if widget_type == "number":
        st.session_state[key] = _parse_number(value)
        return
    st.session_state[key] = value


def _split_pairs(text):
    return [part.strip() for part in (text or "").split("；") if part.strip()]


def _apply_pairs(text, items, disease):
    count = 0
    for segment in _split_pairs(text):
        if "：" not in segment:
            continue
        field, value = segment.split("：", 1)
        item = next(
            (item for item in items if item.get("field") == field and field not in NARRATIVE_FIELDS),
            None,
        )
        if item:
            _set_widget_state(_widget_key(disease, "现病史", field), item, value.strip())
            count += 1
    return count


def _apply_illness_draft(content, items, disease):
    p1 = content.find("发病情况：")
    p2 = content.find("主要症状特点及发展变化：")
    p3 = content.find("伴随症状及与主症关系：")
    if p1 == -1 and p2 == -1 and p3 == -1:
        return _apply_pairs(content, items, disease)

    count = 0
    narrative_specs = [
        ("发病情况：", p1, p2 if p2 > p1 else len(content)),
        ("主要症状特点及发展变化：", p2, p3 if p3 > p2 else len(content)),
    ]
    for header, start, end in narrative_specs:
        if start < 0:
            continue
        field = header.rstrip("：")
        raw = content[start + len(header):end].strip().rstrip("。； \n")
        item = next((item for item in items if item.get("field") == field), None)
        if item:
            _set_widget_state(_widget_key(disease, "现病史", field), item, raw)
            count += 1

    if p3 >= 0:
        field = "伴随症状及与主症关系"
        item = next((item for item in items if item.get("field") == field), None)
        tail = content[p3 + len("伴随症状及与主症关系："):]
        focus_positions = []
        for focus_item in items:
            if focus_item.get("field") in NARRATIVE_FIELDS:
                continue
            idx = tail.find(f"{focus_item.get('field')}：")
            if idx >= 0:
                focus_positions.append(idx)
        if focus_positions:
            boundary = min(focus_positions)
            raw = tail[:boundary].strip().rstrip("。； \n")
            focus_text = tail[boundary:]
        else:
            raw = tail.strip().rstrip("。； \n")
            focus_text = ""
        if item:
            _set_widget_state(_widget_key(disease, "现病史", field), item, raw)
            count += 1
        if focus_text:
            count += _apply_pairs(focus_text, items, disease)
    return count


def apply_draft_to_form(draft_text, framework, disease):
    section_items = {section["name"]: section.get("items", []) for section in framework.get("sections", [])}
    count = 0
    for line in (draft_text or "").splitlines():
        line = line.strip()
        if not line:
            continue
        match = re.match(r"【([^】]+)】(.*)", line)
        if not match:
            continue
        section, content = match.group(1), match.group(2).strip()
        items = section_items.get(section, [])
        if section == "主诉":
            main = re.match(r"^(.*?)\s*([-+]?\d+(?:\.\d+)?)\s*天\s*$", content)
            if main:
                st.session_state[_widget_key(disease, "主诉", "主诉内容")] = main.group(1).strip()
                st.session_state[_widget_key(disease, "主诉", "持续时间")] = float(main.group(2))
                count += 2
            else:
                st.session_state[_widget_key(disease, "主诉", "主诉内容")] = content
                count += 1
            continue
        if section == "现病史":
            count += _apply_illness_draft(content, items, disease)
            continue
        for segment in _split_pairs(content):
            if "：" not in segment:
                continue
            field, value = segment.split("：", 1)
            item = next((item for item in items if item.get("field") == field), None)
            if item:
                _set_widget_state(_widget_key(disease, section, field), item, value.strip())
                count += 1
    return count


def build_pending_framework(category_name):
    return {
        "template_type": "住院大病历",
        "title": f"{category_name}通用模板（待定分型）",
        "sections": [
            {
                "name": "主诉",
                "items": [
                    {"field": "主诉内容", "type": "text", "question": "主诉症状", "reason": "概括就诊主要原因", "required": True, "options": []},
                    {"field": "持续时间", "type": "number", "question": "症状持续天数", "reason": "评估病程长短", "unit": "天", "required": True, "options": []},
                ],
            },
            {
                "name": "既往史",
                "items": [
                    {"field": "既往疾病及手术", "type": "textarea", "question": "既往疾病及手术", "reason": "了解基础疾病与手术史", "required": True},
                ],
            },
            {
                "name": "个人史",
                "items": [
                    {"field": "个人史", "type": "textarea", "question": "个人史", "reason": "记录吸烟、饮酒、职业及生活习惯", "required": True},
                ],
            },
            {
                "name": "家族史",
                "items": [
                    {"field": "家族史", "type": "textarea", "question": "家族史", "reason": "记录家族肿瘤史及遗传病史", "required": True},
                ],
            },
            {
                "name": "体格检查",
                "items": [
                    {"field": "重点体格检查", "type": "textarea", "question": "重点体格检查", "reason": "记录生命体征与重点体征", "required": True},
                ],
            },
            {
                "name": "辅助检查",
                "items": [
                    {"field": "相关辅助检查", "type": "textarea", "question": "相关辅助检查", "reason": "记录实验室与影像检查", "required": True},
                ],
            },
            {
                "name": "初步诊断",
                "items": [
                    {"field": "初步诊断", "type": "text", "question": "初步诊断", "reason": "明确初步诊断", "required": True},
                ],
            },
            {
                "name": "诊疗计划",
                "items": [
                    {"field": "诊疗计划", "type": "textarea", "question": "诊疗计划", "reason": "记录治疗与随访计划", "required": True},
                ],
            },
        ],
    }


def _on_dept_change():
    st.session_state["gen_category"] = None
    st.session_state["gen_disease"] = None


def _on_category_change():
    st.session_state["gen_disease"] = None


def _clear_form(framework, disease):
    for section in framework.get("sections", []):
        for item in section.get("items", []):
            key = _widget_key(disease, section["name"], item.get("field"))
            widget_type = item.get("type")
            if widget_type == "multiselect":
                st.session_state[key] = []
            elif widget_type == "number":
                st.session_state[key] = None
            else:
                st.session_state[key] = ""
    st.session_state[f"{disease}_note"] = ""
    st.session_state["show_field_errors"] = False


dept_name = st.selectbox(
    "科室",
    [d["name"] for d in departments.all_departments()],
    key="gen_dept",
    on_change=_on_dept_change,
)
dept = departments.get_department(dept_name)
dept_categories = departments.department_categories(dept)
category_mode = False
is_pending_subtype = False
if dept_categories:
    category_names = [category["name"] for category in dept_categories]
    if st.session_state.get("gen_category") not in category_names:
        st.session_state["gen_category"] = category_names[0]
    category_name = st.selectbox("疾病分类", category_names, key="gen_category", on_change=_on_category_change)
    category_diseases = departments.category_diseases(dept, category_name)
    st.markdown(
        '<div class="scope-callout">🔀 模板范围：默认生成「具体病种」专属模板；如果想先按大类填写，请选择「按疾病分类生成」。</div>',
        unsafe_allow_html=True,
    )
    if "gen_granularity" not in st.session_state:
        st.session_state["gen_granularity"] = "具体病种（推荐）"
    granularity = st.segmented_control(
        "模板范围",
        ["具体病种（推荐）", "按疾病分类生成"],
        key="gen_granularity",
    )
    granularity = granularity or "具体病种（推荐）"
    if granularity.startswith("按疾病分类"):
        category_mode = True
        subtype_options = ["待定分型"] + category_diseases
        if st.session_state.get("gen_disease") not in subtype_options:
            st.session_state["gen_disease"] = subtype_options[0]
        disease = st.selectbox("具体分型", subtype_options, key="gen_disease")
        is_pending_subtype = disease == "待定分型"
    else:
        if st.session_state.get("gen_disease") not in category_diseases:
            st.session_state["gen_disease"] = category_diseases[0]
        disease = st.selectbox("病种", category_diseases, key="gen_disease")
else:
    category_name = None
    category_diseases = []
    flat_diseases = departments.department_diseases(dept)
    if st.session_state.get("gen_disease") not in flat_diseases:
        st.session_state["gen_disease"] = flat_diseases[0]
    disease = st.selectbox("病种", flat_diseases, key="gen_disease")

if is_pending_subtype:
    data = {"disease_profile": {}, "record_framework": build_pending_framework(category_name), "cards": []}
    meta = {"version": "通用模板"}
else:
    has_shared = kg.has_shared(disease)
    if has_shared:
        source = st.radio("使用版本", ["共享版（当前发布）", "工作区草稿"], horizontal=True)
    else:
        # 新病种刚由用户喂指南生成草稿时，不应强迫用户再手切版本。
        source = "工作区草稿"
        if kg.load_draft(user, disease).get("record_framework", {}).get("sections"):
            st.info("这个病种还没有发布共享版，已自动打开你的工作区草稿。可直接填写；若要给别人用，请到「审核发布」由审核人确认并发布。")
    if source.startswith("共享"):
        if not kg.has_shared(disease):
            st.warning("共享库暂无该病种，请先在「资料库」生成草稿，再到「审核发布」采纳。")
            empty_left, empty_right = st.columns(2)
            if empty_left.button("去资料库上传指南", type="primary", use_container_width=True):
                st.switch_page("src/pages/library.py")
            if empty_right.button("去审核发布", use_container_width=True):
                st.switch_page("src/pages/review.py")
            st.stop()
        data = kg.load_shared(disease)
        meta = kg.shared_meta(disease)
    else:
        draft = kg.load_draft(user, disease)
        if not draft.get("record_framework", {}).get("sections"):
            st.warning("这个病种还没有模板。科室导航里的病种只是入口：请先上传你信任的指南，系统会自动生成专属病历模板、知识卡和原文出处。")
            empty_left, empty_right = st.columns(2)
            if empty_left.button("去资料库上传指南", type="primary", use_container_width=True):
                st.switch_page("src/pages/library.py")
            if empty_right.button("去审核发布", use_container_width=True):
                st.switch_page("src/pages/review.py")
            st.stop()
        data = draft
        meta = {"version": "草稿", "reviewer": user}

profile = data.get("disease_profile", {})
framework = template_quality.upgrade_framework(data.get("record_framework", {}), disease)
cards_list = template_quality.upgrade_cards(data.get("cards", []), disease)
cards_list = template_quality.ensure_concept_cards(framework, cards_list)
cards = {card["name"]: card for card in cards_list}
trust = provenance.assess_trust({"cards": cards_list, "record_framework": framework})

if st.session_state.get("pending_draft_sync"):
    pending_draft = st.session_state.pop("pending_draft_sync")
    st.session_state["sync_feedback"] = apply_draft_to_form(pending_draft, framework, disease)
    # 反填完成后回到真实草稿；在 radio 实例化之前设置是安全的。
    st.session_state["draft_mode"] = "我的草稿"

if st.session_state.get("sync_feedback") is not None:
    synced_count = st.session_state.pop("sync_feedback")
    if synced_count:
        st.success(f"已从直接编辑的草稿回填 {synced_count} 项到上方表单，并切换到「我的草稿」。请逐项核对后再正式生成。")
    else:
        st.warning("没有识别到可回填的内容。请保留【段落】和“字段：内容”的格式；自由文字不会自动映射到字段。")

template_title = framework.get("title") or "住院大病历"
if is_pending_subtype:
    st.markdown(f"### {category_name} · 通用模板（待定分型）")
    st.info("这是该疾病分类的通用基础大病历；选择具体分型后，会自动展开该分型的专属问诊和知识卡片。")
elif category_mode:
    st.markdown(f"### {category_name} / {disease} · {template_title} · v{meta.get('version', '')}")
else:
    st.markdown(f"### {disease} · {template_title} · v{meta.get('version', '')}")
if profile.get("overview"):
    with st.expander("查看疾病画像", expanded=False):
        st.info(profile["overview"])
        if profile.get("key_concepts"):
            st.caption("核心概念：" + "、".join(profile["key_concepts"]))

cards_without_evidence = trust["cards"] - trust["cards_with_evidence"]
if cards_without_evidence == 0 and trust["cards"]:
    evidence_note = f"📚 原文出处：{trust['complete_cards']} 张知识卡已关联指南原文"
    if trust["general_cards"]:
        evidence_note += f"，{trust['general_cards']} 张为通用医学知识（指南未直接覆盖）"
    evidence_note += "。点字段右侧「学一学」可查看原文摘录。"
    st.info(evidence_note)
elif trust["cards"]:
    st.warning(
        f"仍有 {cards_without_evidence} 张知识卡未找到指南出处。"
        f"已关联原文的 {trust['complete_cards']} 张可直接查看；未关联的会明确标注为待核验，不代表指南推荐。"
    )


def _is_blank(value):
    return value is None or value == "" or value == []


def _section_state_key(disease_name, section_name):
    return f"gen_exp_{disease_name}_{section_name}"


def _snapshot_answers(framework_data, disease_name):
    snapshot = {}
    for section in framework_data.get("sections", []):
        for item in section.get("items", []):
            key = _widget_key(disease_name, section["name"], item.get("field", ""))
            default = [] if item.get("type") == "multiselect" else None
            snapshot[(section["name"], item.get("field", ""))] = st.session_state.get(key, default)
    return snapshot


answers = _snapshot_answers(framework, disease)
visible_sections = []
section_stats = {}
missing_required = []
filled_count = 0

for section in framework.get("sections", []):
    section_name = section["name"]
    visible_here = [
        item for item in section.get("items", [])
        if template_quality.is_item_visible(item, answers)
    ]
    required_here = [item for item in visible_here if item.get("required")]
    required_done = 0
    for item in visible_here:
        value = answers.get((section_name, item.get("field", "")))
        if not _is_blank(value):
            filled_count += 1
            if item.get("required"):
                required_done += 1
        elif item.get("required"):
            missing_required.append((section_name, item))
    visible_sections.append((section, visible_here))
    section_stats[section_name] = {
        "visible": len(visible_here),
        "required": len(required_here),
        "required_done": required_done,
        "first_missing_field": next((item.get("field", "") for item in required_here if _is_blank(answers.get((section_name, item.get("field", ""))))), ""),
    }

focus_section = missing_required[0][0] if missing_required else ""
for section in framework.get("sections", []):
    state_key = _section_state_key(disease, section["name"])
    if state_key not in st.session_state:
        st.session_state[state_key] = (section["name"] == focus_section) or (not focus_section and section is framework.get("sections", [None])[0])

focus_marker = f"{disease}:{focus_section}"
if focus_section and st.session_state.get("gen_focus_marker") != focus_marker:
    st.session_state[_section_state_key(disease, focus_section)] = True
    st.session_state["gen_focus_marker"] = focus_marker

progress_note = (
    f"还有 {len(missing_required)} 个必填项待完成 · 当前先处理「{focus_section}」"
    if missing_required
    else "必填项已全部完成 · 可以生成病历"
)
st.markdown(
    ui.progress_header(filled_count, sum(stats["visible"] for stats in section_stats.values()), progress_note),
    unsafe_allow_html=True,
)

action_left, action_right, action_spacer = st.columns([1, 1, 2])
with action_left:
    if st.button("生成病历", type="primary", use_container_width=True, key="gen_top"):
        st.session_state["gen_requested"] = True
        st.session_state["show_field_errors"] = True
        if missing_required:
            st.session_state[_section_state_key(disease, missing_required[0][0])] = True
with action_right:
    if st.button("清空表单", use_container_width=True, key="clear_top"):
        _clear_form(framework, disease)
        for section in framework.get("sections", []):
            st.session_state.pop(_section_state_key(disease, section["name"]), None)
        st.session_state.pop("gen_focus_marker", None)
        st.session_state["draft_mode"] = "示例样稿"
        st.rerun()

if st.session_state.get("show_field_errors") and missing_required:
    first_section, first_item = missing_required[0]
    st.error(
        f"还差 {len(missing_required)} 项必填。已展开「{first_section}」，"
        f"请先完成标红项：{first_item.get('question') or first_item.get('field')}。"
    )
    with st.expander("查看全部未填项", expanded=False):
        for section_name, item in missing_required:
            st.markdown(f"- {section_name} · {item.get('question') or item.get('field')}")

st.caption(
    "填写提示：点击分段标题可展开或收起；带状态的分段会显示必填完成度。"
    "遇到不懂的指标，点右侧「学一学」查看它是什么、为什么问、如何记录及原文出处。"
)
st.caption("字段标记：必填 = 住院大病历必须记录；条件必填 = 出现该情况后必须填写；选填 = 补充信息。")

for section, visible_here in visible_sections:
    section_name = section["name"]
    stats = section_stats[section_name]
    if stats["required"]:
        status_text = f"必填 {stats['required_done']}/{stats['required']}" + (" ✓" if not stats["first_missing_field"] else "")
    else:
        filled_here = sum(1 for item in visible_here if not _is_blank(answers.get((section_name, item.get("field", "")))))
        status_text = f"已填 {filled_here}/{stats['visible']}"
    section_label = f"{section_name}  ·  {status_text}"
    with st.expander(
        section_label,
        expanded=bool(st.session_state.get(_section_state_key(disease, section_name), False)),
        key=_section_state_key(disease, section_name),
    ):
        current_group = None
        for item in section.get("items", []):
            field = item.get("field", "")
            if not template_quality.is_item_visible(item, answers):
                continue
            group = item.get("group", "")
            if group and group != current_group:
                st.markdown(f"**{group}**")
                current_group = group
            question = item.get("question") or field
            card = cards.get(item.get("card") or field)
            direct_sources = provenance.valid_sources(item)

            title_col, icon_col = st.columns([0.8, 0.2])
            with title_col:
                st.markdown(question_title(question, item.get("reason"), item), unsafe_allow_html=True)
            with icon_col:
                if card:
                    with st.popover("📖 学一学", use_container_width=True, help="边填边学：这个指标是什么、为什么问、如何记录"):
                        render_card(card, item)
                elif direct_sources:
                    with st.popover("📚 看依据", use_container_width=True, help="查看本填写项的指南出处"):
                        render_item_sources(item)

            value = render_widget(item, key=f"{disease}_{section['name']}_{field}", label_hidden=True)
            answers[(section["name"], field)] = value
            if (
                st.session_state.get("show_field_errors")
                and item.get("required")
                and _is_blank(value)
            ):
                st.markdown('<div class="field-error">此项必填</div>', unsafe_allow_html=True)
            if item.get("example"):
                st.caption(f"📝 例：{item['example']}")

note_key = f"{disease}_note"
note = st.text_area("补充说明（自由发挥）", key=note_key, placeholder="需要额外记录的内容…")


def format_answer_value(item, value):
    if item.get("type") == "multiselect":
        return "、".join(value)
    if item.get("type") == "number":
        if isinstance(value, float) and value.is_integer():
            value = int(value)
        if item.get("unit"):
            unit = str(item["unit"])
            return f"{value}{unit}" if unit in COMPACT_UNITS else f"{value} {unit}"
    return str(value)


def compose_record(answers, framework, note):
    def clause(value):
        return str(value).strip().rstrip("。；;，,")

    lines = []
    for section in framework.get("sections", []):
        name = section["name"]
        if name == "主诉":
            content = answers.get(("主诉", "主诉内容"), "")
            days = answers.get(("主诉", "持续时间"), "")
            if isinstance(days, float) and days.is_integer():
                days = int(days)
            days = "" if _is_blank(days) else f" {days} 天"
            if content:
                lines.append(f"【主诉】{content}{days}")
            continue

        if name == "现病史":
            narratives = []
            focus_items = []
            for item in section.get("items", []):
                field = item.get("field", "")
                if not template_quality.is_item_visible(item, answers):
                    continue
                value = answers.get((name, field))
                if value in (None, "", []):
                    continue
                formatted = format_answer_value(item, value)
                if field in NARRATIVE_FIELDS:
                    narratives.append(f"{field}：{clause(formatted)}")
                else:
                    focus_items.append(f"{field}：{clause(formatted)}")
            parts = []
            if narratives:
                parts.append("。".join(narratives))
            if focus_items:
                parts.append("；".join(focus_items))
            if parts:
                lines.append("【现病史】" + "。".join(parts) + "。")
            continue

        filled = []
        for item in section.get("items", []):
            field = item.get("field", "")
            if not template_quality.is_item_visible(item, answers):
                continue
            value = answers.get((name, field))
            if value in (None, "", []):
                continue
            filled.append(f"{field}：{clause(format_answer_value(item, value))}")
        if filled:
            lines.append(f"【{name}】" + "；".join(filled) + "。")
    if note.strip():
        lines.append(f"【补充说明】{note.strip()}")
    return "\n\n".join(lines)


def _example_value(item):
    widget_type = item.get("type")
    example = str(item.get("example") or "")
    if widget_type == "yesno":
        if example.startswith("无"):
            return "无"
        if example.startswith("有"):
            return "有"
        if any(token in example for token in ("不详", "未知", "未检测", "未查", "未做")):
            return "不详"
        if example.startswith(("未", "否")):
            return "无"
        if example.strip():
            # “父亲 68 岁确诊前列腺癌”“母亲乳腺癌”等示例显然表示“有”。
            return "有"
        return "不详"
    if widget_type == "number":
        return _parse_number(example)
    if widget_type == "select":
        options = item.get("options", [])
        if example in options:
            return example
        contained = [option for option in options if option and (option in example or example.rstrip("。；;") in option)]
        return max(contained, key=len) if contained else (options[0] if options else "")
    if widget_type == "multiselect":
        options = item.get("options", [])
        parts = [part.strip() for part in re.split(r"[、，,]", example) if part.strip()]
        selected = [part for part in parts if part in options]
        return selected or (options[:1] if options else [])
    return example or item.get("placeholder") or ""


def build_example_answers(framework):
    result = {}
    for section in framework.get("sections", []):
        for item in section.get("items", []):
            result[(section["name"], item.get("field", ""))] = _example_value(item)
    return result


def build_example_draft(framework):
    """独立示例患者：条件字段按示例答案本身判断，不与真实输入混在一起。"""
    return compose_record(build_example_answers(framework), framework, "")


def build_live_draft(framework, answers, note):
    """只使用用户真实填写的内容；未填就是未填，绝不用示例补齐。"""
    return compose_record(answers, framework, note)


def _load_into_editor(text, origin):
    st.session_state["manual_draft"] = text
    st.session_state["manual_origin"] = origin
    st.session_state["draft_mode"] = "直接改草稿"
    st.session_state["prev_draft_mode"] = "直接改草稿"


example_text = build_example_draft(framework)
live_text = build_live_draft(framework, answers, note)
st.markdown("---")
st.markdown("### 先看样稿，再决定怎么填")
st.caption(
    "「示例样稿」用示例患者展示完整病历的大致长相，方便你判断字段、知识卡和表达是否合用；它不是你的输入，也不会被导出。"
    "「我的草稿」只显示你实际填写的内容。也可以直接编辑一份草稿，再一键回填上方表单。"
)

if st.session_state.get("draft_mode") not in PREVIEW_MODES:
    st.session_state["draft_mode"] = "示例样稿"
previous_filled = st.session_state.get("_gen_prev_filled_count", 0)
if filled_count > 0 and previous_filled == 0 and st.session_state.get("draft_mode") == "示例样稿":
    st.session_state["draft_mode"] = "我的草稿"
st.session_state["_gen_prev_filled_count"] = filled_count

draft_mode = st.radio("草稿模式", PREVIEW_MODES, horizontal=True, key="draft_mode")

if draft_mode == "示例样稿":
    st.markdown(
        '<div class="sample-banner">示例患者 · 虚构数据 · 只用于预览模板长相，不是指南原文，也不是你的病历</div>',
        unsafe_allow_html=True,
    )
    st.text_area("示例样稿（只读）", value=example_text, height=360, disabled=True, key="example_preview_readonly")
    st.button(
        "满意这个长相？从示例样稿开始直接改",
        use_container_width=True,
        on_click=_load_into_editor,
        args=(example_text, "示例样稿"),
        key="edit_example_button",
    )
    st.caption("直接改时可以先删改措辞、合并重复项，再点回填，把内容送回上面各字段；无法识别的自由文字会保留在草稿中，不会悄悄覆盖字段。")
elif draft_mode == "我的草稿":
    if live_text:
        st.caption("仅包含你实际填写的内容，随上方表单实时更新。")
        st.text_area("我的草稿（只读）", value=live_text, height=360, disabled=True, key="live_preview_readonly")
    else:
        st.info("还没有填写内容。这里不会用示例值冒充你的草稿；可以先看「示例样稿」，或返回上方填写任意一项。")
        st.text_area("我的草稿（只读）", value="", height=160, disabled=True, key="live_preview_empty")
else:
    if st.session_state.get("prev_draft_mode") != "直接改草稿" or "manual_draft" not in st.session_state:
        if live_text:
            st.session_state["manual_draft"] = live_text
            st.session_state["manual_origin"] = "我的草稿"
        else:
            st.session_state["manual_draft"] = example_text
            st.session_state["manual_origin"] = "示例样稿"
    origin = st.session_state.get("manual_origin", "示例样稿")
    origin_left, origin_right = st.columns(2)
    with origin_left:
        st.button(
            "重新载入示例样稿",
            use_container_width=True,
            on_click=_load_into_editor,
            args=(example_text, "示例样稿"),
            key="reload_example_button",
        )
    with origin_right:
        st.button(
            "重新载入我的草稿",
            use_container_width=True,
            disabled=not bool(live_text),
            on_click=_load_into_editor,
            args=(live_text, "我的草稿"),
            key="reload_live_button",
        )
    if origin == "示例样稿":
        st.markdown(
            '<div class="sample-banner">当前起点：示例样稿（虚构数据）。直接修改不会自动写入表单，确认后请点下方回填按钮。</div>',
            unsafe_allow_html=True,
        )
    else:
        st.caption("当前起点：我的草稿。直接修改不会自动覆盖上方表单，确认后请点回填按钮。")
    manual_draft = st.text_area("可直接编辑的草稿", key="manual_draft", height=360)
    st.caption("保留【段落】和“字段：内容”的格式，平台才能识别并填回对应字段；自由段落只留在草稿文本中。")
    if st.button("把编辑后的草稿回填到上方表单", type="primary", use_container_width=True, key="sync_manual_button"):
        st.session_state["pending_draft_sync"] = manual_draft
        st.rerun()

st.session_state["prev_draft_mode"] = draft_mode

if st.session_state.pop("gen_requested", False):
    if missing_required:
        # 顶部已展示错误摘要并展开第一个缺失分段，这里不重复。
        pass
    else:
        st.session_state["show_field_errors"] = False
        record = compose_record(answers, framework, note)
        if not record.strip():
            st.warning("请先填写内容。")
        else:
            st.markdown("### 生成结果（教学草稿 · 需审核）")
            st.caption("以下只使用真实填写项，不包含示例值。用于教学练习，不可未经带教老师审核直接作为临床病历。")
            st.text_area("可复制", value=record, height=320, key="generated_record_text")
            st.download_button(
                "下载（TXT）",
                data=record,
                file_name=f"{disease}_住院大病历_教学草稿.txt",
                mime="text/plain",
                use_container_width=True,
            )
