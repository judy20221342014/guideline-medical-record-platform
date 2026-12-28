# -*- coding: utf-8 -*-
import sys
from pathlib import Path

import streamlit as st

from src import auth, kg, ui


PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


st.set_page_config(
    page_title="病历模板智能生成平台",
    page_icon="🩺",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.dialog("平台使用帮助")
def show_help():
    st.markdown("平台按「先沉淀知识，再驱动生成」运行，核心流程只有四步。")
    st.markdown(
        ui.help_step(1, "资料库：102 个病种是可按需创建的入口。没有现成模板时，上传你信任的指南，AI 通读后生成草稿。"),
        unsafe_allow_html=True,
    )
    st.markdown(
        ui.help_step(2, "审核发布：核对知识卡、补齐原文出处并由审核人发布；没有出处的卡片不能标记为已审定。"),
        unsafe_allow_html=True,
    )
    st.markdown(
        ui.help_step(3, "模板生成：按段落折叠填写；点「学一学」就在填写现场理解指标，先看示例样稿也可以直接改草稿再回填。"),
        unsafe_allow_html=True,
    )
    st.markdown(
        ui.help_step(4, "设置：每个人在「我的 DeepSeek API Key」里填写、测试并加密保存自己的 Key；管理员可另配公共兜底 Key。"),
        unsafe_allow_html=True,
    )
    st.caption("关键点：知识卡的指南原文出处会自动检索并逐字核对；示例值只用于预览，不会冒充你的病历。")


ui.inject_css()
identity = auth.require_identity()

with st.sidebar:
    st.markdown(
        '<div class="side-brand">'
        '<div class="side-logo">🩺</div>'
        '<div class="side-name">病历模板智能生成平台</div>'
        '<div class="side-tag">指南驱动 · 边填边学</div>'
        "</div>",
        unsafe_allow_html=True,
    )
    st.caption("仅供教学科研使用，请勿输入真实患者隐私信息。")

    if identity.get("demo"):
        if "current_user" not in st.session_state:
            st.session_state["current_user"] = "朱昊天"
        st.text_input("当前用户", key="current_user")
        st.caption("本地演示模式：未启用登录与角色隔离，请勿直接公开到公网。")
    else:
        st.markdown(f"**{identity.get('display_name') or identity.get('username')}** · {auth.role_label(identity)}")
        st.caption("已登录。上传与发布权限跟随账号角色。")
        if st.button("退出登录", use_container_width=True):
            auth.logout()

    user = st.session_state["current_user"]
    side_left, side_right = st.columns(2)
    side_left.metric("共享模板", len(kg.list_shared_diseases()))
    side_right.metric("我的草稿", len(kg.list_drafts(user)))

    if st.button("使用帮助", use_container_width=True):
        show_help()

pages = [st.Page("src/pages/landing.py", title="首页", icon="🏠", default=True)]
# 页面本身也有服务端角色校验；这里同时隐藏无权入口，避免误点。
if identity.get("demo") or auth.has_role(identity, "contributor"):
    pages.append(st.Page("src/pages/library.py", title="资料库", icon="📚"))
if identity.get("demo") or auth.has_role(identity, "reviewer"):
    pages.append(st.Page("src/pages/review.py", title="审核发布", icon="✅"))
pages.append(st.Page("src/pages/generator.py", title="模板生成", icon="🧩"))
pages.append(st.Page("src/pages/settings.py", title="设置", icon="⚙️"))

st.navigation(pages).run()
