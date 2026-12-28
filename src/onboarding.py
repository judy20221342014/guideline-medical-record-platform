# -*- coding: utf-8 -*-
"""新手引导与轻量提示：第一次使用时的教学式提示。"""

import streamlit as st

from src import ui


def inject_css():
    ui.inject_css()


def section_header(name: str) -> str:
    return ui.section_header(name)


def render_welcome_guide():
    if st.session_state.get("guide_done"):
        return
    with st.container(border=True):
        st.markdown("### 👋 第一次使用？花 10 秒了解一下")
        st.markdown(
            "1. 「资料库」里像医院挂号一样，先选科室、再选病种。\n"
            "2. 上传该病种的指南，让 AI 通读并生成草稿。\n"
            "3. 「审核发布」里把草稿采纳进共享权威库。\n"
            "4. 「模板生成」里选病种，逐项填写病历，点 📖 看知识卡片。"
        )
        if st.button("知道了，开始使用", type="primary", use_container_width=True):
            st.session_state["guide_done"] = True
            st.rerun()
