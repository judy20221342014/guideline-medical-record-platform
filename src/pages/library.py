# -*- coding: utf-8 -*-
import io
import sys
from datetime import datetime
from pathlib import Path

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src import auth, departments, kg, llm, source_finder, ui
from src.kg_validate import validate_kg


MATERIALS_ROOT = PROJECT_ROOT / "data" / "资料库"
RECYCLE_ROOT = PROJECT_ROOT / "data" / "回收站"


@st.dialog("删除已归档指南")
def confirm_delete(stem, raw_dir):
    st.warning(f"「{stem}」将被移入回收站，之后仍可恢复。")
    left, right = st.columns(2)
    if left.button("确认删除", type="primary", use_container_width=True):
        recycle_dir = RECYCLE_ROOT / f"{stem}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        recycle_dir.mkdir(parents=True, exist_ok=True)
        for path in raw_dir.iterdir():
            if path.is_file() and path.stem == stem:
                path.rename(recycle_dir / path.name)
        st.toast("已移入回收站")
        st.rerun()
    if right.button("取消", use_container_width=True):
        st.rerun()


ui.page_header(
    "📚",
    "资料库",
    "科室与病种是可按需创建的框架：已有共享模板可直接用；没有现成模板时，上传你信任的指南，AI 通读后生成草稿。",
)

identity = auth.require_role("contributor", "上传指南或使用 AI 生成草稿")
user = identity["username"]

def extract_text(uploaded):
    data = uploaded.getvalue()
    if uploaded.name.lower().endswith(".pdf"):
        from PyPDF2 import PdfReader

        reader = PdfReader(io.BytesIO(data))
        return "\n".join((page.extract_text() or "") for page in reader.pages)
    import docx

    doc = docx.Document(io.BytesIO(data))
    return "\n".join(p.text for p in doc.paragraphs if p.text.strip())


def run_generation(disease, source, text, clear_pending=False):
    api_key = llm.load_api_key(user)
    if not api_key:
        st.error("你还没有配置自己的 DeepSeek API Key。请到「设置」填写并测试自己的 Key；也可以请管理员配置服务器公共 Key 作为兜底。")
        if st.button("去设置", use_container_width=True):
            st.switch_page("src/pages/settings.py")
        st.stop()
    extra_source_reports = []
    with st.status("AI 正在通读指南…", expanded=True) as status:
        try:
            status.write("正在解析指南并提取诊疗要点…")
            result = llm.analyze_guideline(
                text,
                disease,
                api_key=api_key,
                department_name=departments.department_of(disease) or "",
            )
            status.write("正在生成疾病画像与病历框架…")
            existing = kg.load_draft(user, disease)
            preserved = []
            if existing.get("record_framework", {}).get("sections"):
                result["cards"], preserved = kg.preserve_reviewed_cards(
                    result["cards"], existing.get("cards", [])
                )
            status.write("正在用原文核对知识卡出处，并为遗漏的卡片自动检索…")
            guides = source_finder.guides_from_full_text(text)
            if guides:
                def _source_progress(current, total, name, label):
                    status.write(f"出处核对 {current}/{total} · {name} · {label}")

                result["cards"], extra_source_reports = source_finder.enrich_cards_with_sources(
                    result["cards"], guides, api_key, max_windows=10, on_progress=_source_progress
                )
            kg.save_draft(user, disease, result, source=source)
            status.update(label="草稿生成完成", state="complete", expanded=False)
        except Exception as exc:
            status.update(label="生成失败", state="error", expanded=True)
            st.error(f"生成失败：{exc}")
            st.stop()
    validation = validate_kg(kg.load_draft(user, disease))
    if validation["issues"]:
        st.warning("生成结果存在需修复的问题（不影响保存草稿）：")
        for issue in validation["issues"]:
            st.markdown(f"- {issue}")
    elif validation["warnings"]:
        st.info("生成完成，建议关注：")
        for warning in validation["warnings"]:
            st.markdown(f"- {warning}")
    if preserved:
        st.info("已保留人工审定的卡片：" + "、".join(preserved))
    auto_found = sum(1 for report in extra_source_reports if report["status"] == "found")
    auto_missed = [report["card"] for report in extra_source_reports if report["status"] == "not_found"]
    if extra_source_reports:
        st.info(
            f"指南出处检查完成：自动检索并逐字核对补充 {auto_found} 张；"
            f"已有出处或已审定的卡片保持不变。"
        )
    if auto_missed:
        st.warning("以下卡片暂未找到可直接引用的原文，可在审核页重试或手工补充：" + "、".join(auto_missed))
    if clear_pending:
        st.session_state.pop("pending_upload", None)
    st.success("草稿已更新。")
    next_left, next_right = st.columns(2)
    if next_left.button("去审核发布", type="primary", use_container_width=True):
        st.switch_page("src/pages/review.py")
    if next_right.button("去模板生成", use_container_width=True):
        st.switch_page("src/pages/generator.py")


def render_department_grid():
    st.markdown("### 选择科室")
    depts = departments.all_departments()
    cols = st.columns(4)
    for index, dept in enumerate(depts):
        with cols[index % 4]:
            with st.container(border=True):
                if st.button(
                    f"{dept['icon']} {dept['name']}",
                    key=f"dept_{index}",
                    use_container_width=True,
                ):
                    st.session_state["lib_dept"] = dept["name"]
                    st.session_state["lib_category"] = None
                    st.session_state["lib_disease"] = None
                    st.rerun()


def render_category_grid(dept_name):
    dept = departments.get_department(dept_name)
    st.markdown(f"### {dept['icon']} {dept_name} · 选择疾病分类")
    categories = departments.department_categories(dept)
    cols = st.columns(3)
    for index, category in enumerate(categories):
        with cols[index % 3]:
            with st.container(border=True):
                selected = category["name"] == st.session_state.get("lib_category")
                if st.button(
                    category["name"],
                    key=f"category_{index}",
                    use_container_width=True,
                    type="primary" if selected else "secondary",
                ):
                    st.session_state["lib_category"] = category["name"]
                    st.session_state["lib_disease"] = None
                    st.rerun()
    if st.button("← 返回科室", use_container_width=False):
        st.session_state["lib_dept"] = None
        st.session_state["lib_category"] = None
        st.session_state["lib_disease"] = None
        st.rerun()


def render_disease_grid(dept_name, category_name=None):
    dept = departments.get_department(dept_name)
    title = f"### {dept['icon']} {dept_name}"
    if category_name:
        title += f" / {category_name}"
        diseases = departments.category_diseases(dept, category_name)
    else:
        diseases = departments.department_diseases(dept)
    st.markdown(f"{title} · 选择病种")
    st.caption("标记说明：可直接用 = 已有共享模板；我的草稿 = 自己已生成；可上传创建 = 暂无模板，上传指南后从零生成。")
    if category_name:
        generic_disease = departments.category_generic_disease(category_name)
        with st.container(border=True):
            if st.button(
                f"📁 {category_name}（大类通用指南）",
                key=f"generic_{category_name}",
                use_container_width=True,
            ):
                st.session_state["lib_disease"] = generic_disease
                st.rerun()
    cols = st.columns(3)
    for index, disease in enumerate(diseases):
        if kg.has_shared(disease):
            state = "可直接用"
        elif kg.load_draft(user, disease).get("record_framework", {}).get("sections"):
            state = "我的草稿"
        else:
            state = "可上传创建"
        with cols[index % 3]:
            with st.container(border=True):
                selected = disease == st.session_state.get("lib_disease")
                if st.button(
                    f"{disease} · {state}",
                    key=f"disease_{index}",
                    use_container_width=True,
                    type="primary" if selected else "secondary",
                ):
                    st.session_state["lib_disease"] = disease
                    st.rerun()
    back_label = "← 返回疾病分类" if category_name else "← 返回科室"
    if st.button(back_label, use_container_width=False):
        st.session_state["lib_disease"] = None
        if not category_name:
            st.session_state["lib_dept"] = None
            st.session_state["lib_category"] = None
        st.rerun()


def render_disease_panel(dept_name, disease, category_name=None):
    is_generic = bool(category_name and disease == departments.category_generic_disease(category_name))
    if is_generic:
        breadcrumb_parts = [dept_name, category_name, "大类通用指南"]
        raw_dir = MATERIALS_ROOT / dept_name / category_name / "指南"
    else:
        breadcrumb_parts = [dept_name, category_name, disease] if category_name else [dept_name, disease]
        raw_dir = MATERIALS_ROOT / dept_name / disease / "指南"
    st.markdown(ui.breadcrumb(breadcrumb_parts), unsafe_allow_html=True)

    txt_files = sorted(raw_dir.glob("*.txt")) if raw_dir.exists() else []
    draft_exists = bool(kg.load_draft(user, disease).get("record_framework", {}).get("sections"))

    with st.expander("📥 上传并归档指南", expanded=True):
        uploaded = st.file_uploader("选择 PDF 或 Word 文件", type=["pdf", "docx"], key=f"up_{disease}")
        if uploaded is not None:
            try:
                text = extract_text(uploaded)
            except Exception as exc:
                st.error(f"文件解析失败：{exc}")
                st.stop()
            if len(text.strip()) < 200:
                st.error("提取到的文本过短，请确认文件可正常读取。")
            else:
                st.success(f"已解析全文，共 {len(text):,} 字。")
                st.session_state["pending_upload"] = {"name": uploaded.name, "text": text}
                source = st.text_input("来源名称", value=Path(uploaded.name).stem)
                if st.button("保存并归档", type="primary", use_container_width=True):
                    raw_dir.mkdir(parents=True, exist_ok=True)
                    (raw_dir / uploaded.name).write_bytes(uploaded.getvalue())
                    txt_path = raw_dir / f"{Path(uploaded.name).stem}.txt"
                    txt_path.write_text(text, encoding="utf-8")
                    st.session_state["last_guideline_txt"] = str(txt_path)
                    st.session_state.pop("pending_upload", None)
                    txt_files = sorted(raw_dir.glob("*.txt")) if raw_dir.exists() else []
                    st.success("指南已归档，请在下方选择生成方式。")

    st.markdown("### 已归档指南")
    all_files = sorted(raw_dir.iterdir()) if raw_dir.exists() else []
    if all_files:
        stems = sorted({path.stem for path in all_files if path.is_file()})
        for stem in stems:
            col_name, col_action = st.columns([0.82, 0.18])
            col_name.markdown(f"- {stem}")
            if col_action.button("删除", key=f"del_{stem}", use_container_width=True):
                confirm_delete(stem, raw_dir)
    else:
        st.caption("暂无，请先上传并归档。")

    if txt_files:
        st.markdown("### 生成 / 更新草稿")
        pending = st.session_state.get("pending_upload")
        if pending:
            st.info("你刚上传了一份指南还没归档，点「综合全部指南」会自动把它一起算进去。")
        else:
            st.caption("综合会使用下面「已归档指南」列表里的全部文件。")
        col_all, col_latest = st.columns(2)
        with col_all:
            if st.button("综合全部指南生成草稿", type="primary", use_container_width=True):
                pending = st.session_state.get("pending_upload")
                if pending:
                    raw_dir.mkdir(parents=True, exist_ok=True)
                    (raw_dir / f"{Path(pending['name']).stem}.txt").write_text(pending["text"], encoding="utf-8")
                    st.session_state.pop("pending_upload", None)
                combined_parts = [
                    f"【来源：{path.stem}】\n{path.read_text(encoding='utf-8')}" for path in txt_files
                ]
                if pending and not any(Path(pending["name"]).stem == path.stem for path in txt_files):
                    combined_parts.append(f"【来源：{Path(pending['name']).stem}】\n{pending['text']}")
                run_generation(disease, f"综合 {len(combined_parts)} 份指南", "\n\n".join(combined_parts))
        with col_latest:
            latest = st.session_state.get("last_guideline_txt")
            if pending:
                if st.button("仅用刚上传的这份指南生成", use_container_width=True):
                    run_generation(disease, Path(pending["name"]).stem, pending["text"], clear_pending=True)
            elif latest and Path(latest).exists():
                if st.button("仅用最近归档的指南生成", use_container_width=True):
                    run_generation(disease, Path(latest).stem, Path(latest).read_text(encoding="utf-8"))
            else:
                st.caption("上传后会出现「仅用这份」选项。")

    draft_exists = bool(kg.load_draft(user, disease).get("record_framework", {}).get("sections"))
    if draft_exists:
        st.success("工作区已有草稿。")
        if st.button("去审核发布", type="primary", use_container_width=True):
            st.switch_page("src/pages/review.py")
    else:
        st.info("该病种暂无草稿。")

    back_label = "← 返回病种"
    if st.button(back_label, use_container_width=False):
        st.session_state["lib_disease"] = None
        if not category_name:
            st.session_state["lib_category"] = None
        st.rerun()


dept = st.session_state.get("lib_dept")
disease_category = st.session_state.get("lib_category")
disease = st.session_state.get("lib_disease")

if dept:
    dept_obj = departments.get_department(dept)
    if dept_obj:
        valid_diseases = departments.department_diseases(dept_obj)
        valid_categories = [category["name"] for category in departments.department_categories(dept_obj)]
        if disease and disease not in valid_diseases:
            generic_ok = bool(
                disease_category
                and disease == departments.category_generic_disease(disease_category)
            )
            if not generic_ok:
                st.session_state["lib_disease"] = None
                disease = None
        if disease_category and disease_category not in valid_categories:
            st.session_state["lib_category"] = None
            disease_category = None

if dept is None:
    render_department_grid()
elif departments.department_categories(departments.get_department(dept)):
    if disease_category is None:
        render_category_grid(dept)
    elif disease is None:
        render_disease_grid(dept, disease_category)
    else:
        render_disease_panel(dept, disease, disease_category)
elif disease is None:
    render_disease_grid(dept)
else:
    render_disease_panel(dept, disease)
