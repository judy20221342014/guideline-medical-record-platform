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


REFERENCE_MATERIALS_ROOT = PROJECT_ROOT / "data" / "资料库"


@st.dialog("删除已归档指南")
def confirm_delete(stem, raw_dir):
    st.warning(f"「{stem}」将被移入回收站，之后仍可恢复。")
    left, right = st.columns(2)
    if left.button("确认删除", type="primary", use_container_width=True):
        recycle_dir = source_finder.user_materials_root(user) / "_回收站" / f"{stem}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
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
    "每个人都可以上传自己的指南并用个人 Key 生成自己的工作区草稿；也可以使用平台参考指南。个人草稿只在你自己的工作区，发布共享版才需要审核。",
)

identity = auth.require_role("learner", "使用资料库、上传自己的指南或生成个人草稿")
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
    if auth.has_role(identity, "reviewer"):
        if next_left.button("去审核发布", type="primary", use_container_width=True):
            st.switch_page("src/pages/review.py")
        if next_right.button("去模板生成", use_container_width=True):
            st.switch_page("src/pages/generator.py")
    else:
        if st.button("用我的草稿填写病历", type="primary", use_container_width=True):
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


def _safe_upload_name(name):
    safe = Path(str(name or "").replace("\\", "/")).name.strip()
    if not safe or safe in {".", ".."} or Path(safe).suffix.lower() not in {".pdf", ".docx"}:
        raise ValueError("仅支持 PDF 或 DOCX 文件，文件名不能包含路径信息")
    return safe


def _materials_dir(root, dept_name, disease, category_name=None):
    if category_name and disease == departments.category_generic_disease(category_name):
        return root / dept_name / category_name / "指南"
    return root / dept_name / disease / "指南"


def _combined_guides(paths):
    return "\n\n".join(f"【来源：{path.stem}】\n{path.read_text(encoding='utf-8')}" for path in paths)


def render_disease_panel(dept_name, disease, category_name=None):
    is_generic = bool(category_name and disease == departments.category_generic_disease(category_name))
    if is_generic:
        breadcrumb_parts = [dept_name, category_name, "大类通用指南"]
    else:
        breadcrumb_parts = [dept_name, category_name, disease] if category_name else [dept_name, disease]
    st.markdown(ui.breadcrumb(breadcrumb_parts), unsafe_allow_html=True)

    reference_dir = _materials_dir(REFERENCE_MATERIALS_ROOT, dept_name, disease, category_name)
    my_dir = _materials_dir(source_finder.user_materials_root(user), dept_name, disease, category_name)
    reference_files = sorted(reference_dir.glob("*.txt")) if reference_dir.exists() else []
    st.caption("个人指南与生成的草稿只写入你自己的账号目录，不会修改别人的指南或草稿。平台参考指南是公共只读资料。")

    with st.expander("📥 上传并归档我的指南", expanded=True):
        uploaded = st.file_uploader("选择 PDF 或 Word 文件", type=["pdf", "docx"], key=f"up_{disease}")
        if uploaded is not None:
            try:
                safe_name = _safe_upload_name(uploaded.name)
                text = extract_text(uploaded)
            except Exception as exc:
                st.error(f"文件解析失败：{exc}")
                st.stop()
            if len(text.strip()) < 200:
                st.error("提取到的文本过短，请确认文件可正常读取。")
            else:
                st.success(f"已解析「{safe_name}」全文，共 {len(text):,} 字。")
                st.session_state["pending_upload"] = {"name": safe_name, "text": text}
                if st.button("保存并归档到我的指南", type="primary", use_container_width=True):
                    my_dir.mkdir(parents=True, exist_ok=True)
                    (my_dir / safe_name).write_bytes(uploaded.getvalue())
                    txt_path = my_dir / f"{Path(safe_name).stem}.txt"
                    txt_path.write_text(text, encoding="utf-8")
                    st.session_state["last_guideline_txt"] = str(txt_path)
                    st.session_state.pop("pending_upload", None)
                    st.success("指南已归档到「我的指南」，可在下方生成或更新我的草稿。")

    my_files = sorted(my_dir.glob("*.txt")) if my_dir.exists() else []
    st.markdown("### 我的指南")
    if my_files:
        for stem in sorted({path.stem for path in my_dir.iterdir() if path.is_file()}):
            col_name, col_action = st.columns([0.82, 0.18])
            col_name.markdown(f"- {stem}")
            if col_action.button("删除", key=f"del_my_{stem}", use_container_width=True):
                confirm_delete(stem, my_dir)
    else:
        st.caption("你还没有上传自己的指南。可以上传 PDF/Word，或者直接使用下面的平台参考指南。")

    if reference_files:
        st.markdown("### 平台参考指南（只读）")
        for path in reference_files:
            st.markdown(f"- {path.stem}")
        st.caption("平台内置给所有人参考，不能在这里删除；它们不会混入你的「我的指南」。")

    pending = st.session_state.get("pending_upload")
    latest = st.session_state.get("last_guideline_txt")
    latest_path = Path(latest) if latest else None
    try:
        latest_valid = bool(latest_path and latest_path.exists() and latest_path.resolve().is_relative_to(my_dir.resolve()))
    except OSError:
        latest_valid = False

    if my_files or pending:
        st.markdown("### 生成 / 更新我的草稿")
        st.caption("只综合你自己上传的指南；AI 生成结果只写入你的工作区草稿，不会发布到共享库。")
        if pending:
            st.info("你刚上传了一份指南还没归档，点「综合我的全部指南」会自动把它一起算进去。")
        col_all, col_latest = st.columns(2)
        with col_all:
            if st.button("综合我的全部指南生成草稿", type="primary", use_container_width=True, key="generate_my_all"):
                if pending:
                    my_dir.mkdir(parents=True, exist_ok=True)
                    (my_dir / f"{Path(pending['name']).stem}.txt").write_text(pending["text"], encoding="utf-8")
                    st.session_state.pop("pending_upload", None)
                paths = sorted(my_dir.glob("*.txt"))
                run_generation(disease, f"我的指南（{len(paths)}份）", _combined_guides(paths))
        with col_latest:
            if pending:
                if st.button("仅用刚上传的这份指南生成", use_container_width=True, key="generate_my_latest_pending"):
                    run_generation(disease, Path(pending["name"]).stem, pending["text"], clear_pending=True)
            elif latest_valid:
                if st.button("仅用最近归档的我的指南生成", use_container_width=True, key="generate_my_latest"):
                    run_generation(disease, latest_path.stem, latest_path.read_text(encoding="utf-8"))
            else:
                st.caption("归档后，这里可以仅用最近上传的我的指南更新草稿。")

    if reference_files:
        st.markdown("### 用平台参考指南生成")
        st.caption("没有自己的指南时，也可以先用平台参考指南生成；结果只写入你自己的草稿，不会改参考库或别人的草稿。")
        if st.button(
            f"用平台参考指南生成我的草稿（{len(reference_files)}份）",
            type="primary" if not (my_files or pending) else "secondary",
            use_container_width=True,
            key="generate_reference_all",
        ):
            run_generation(disease, f"平台参考指南（{len(reference_files)}份）", _combined_guides(reference_files))

    if not (my_files or pending or reference_files):
        st.info("暂无可用的指南。请先在上方上传并归档你的指南。")

    draft_exists = bool(kg.load_draft(user, disease).get("record_framework", {}).get("sections"))
    if draft_exists:
        st.success("你的工作区已有该病种草稿，只有你自己能看到和填写。")
        action_left, action_right = st.columns(2)
        if action_left.button("用我的草稿填写病历", type="primary", use_container_width=True, key="use_my_draft"):
            st.switch_page("src/pages/generator.py")
        if auth.has_role(identity, "reviewer"):
            if action_right.button("去审核草稿", use_container_width=True, key="go_review_from_library"):
                st.switch_page("src/pages/review.py")
    else:
        st.info("你的工作区还没有该病种草稿。")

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
