# -*- coding: utf-8 -*-
import streamlit as st

from src import auth, departments, kg, ui


identity = auth.current_identity()
user = st.session_state.get("current_user", "默认用户")
catalog = departments.all_diseases()

hero_left, hero_right = st.columns([1.02, 1])

with hero_left:
    st.markdown(
        '<span class="hero-eyebrow">指南驱动 · 病历模板学习平台</span>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<div class="hero-title">把指南，变成一份会问对问题的病历。</div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<div class="hero-sub">选择一个病种，上传你信任的指南；AI 把材料整理成可填写、可核对的专属病历模板。填写时，遇到不懂的指标就顺手学一学。</div>',
        unsafe_allow_html=True,
    )
    cta_left, cta_right = st.columns(2)
    if auth.has_role(identity, "contributor"):
        if cta_left.button("上传指南，创建模板", type="primary", use_container_width=True):
            st.switch_page("src/pages/library.py")
        if cta_right.button("打开已有模板", use_container_width=True):
            st.switch_page("src/pages/generator.py")
    else:
        if cta_left.button("打开模板，边填边学", type="primary", use_container_width=True):
            st.switch_page("src/pages/generator.py")

with hero_right:
    st.markdown(ui.hero_illustration(), unsafe_allow_html=True)

metric_left, metric_center, metric_right = st.columns(3)
metric_left.metric("可用共享模板", len(kg.list_shared_diseases()))
metric_center.metric("可按需创建", f"{len(catalog)} 个病种")
metric_right.metric("我的草稿", len(kg.list_drafts(user)))
st.caption(
    f"{len(departments.all_departments())} 个科室、{len(catalog)} 个病种是大家按需投喂指南的导航框架，不代表已经预置了同样数量的模板。"
    "没有现成共享模板时，上传你信任的指南就能生成自己的草稿。"
)

st.markdown('<div class="section-title">为谁设计</div>', unsafe_allow_html=True)
audience_cols = st.columns(3)
with audience_cols[0]:
    st.markdown(ui.audience_card("🧑‍⚕️", "规培生", "少漏问、写规范"), unsafe_allow_html=True)
with audience_cols[1]:
    st.markdown(ui.audience_card("🩺", "年轻医生", "边写病历边查指南"), unsafe_allow_html=True)
with audience_cols[2]:
    st.markdown(ui.audience_card("📋", "带教老师", "核对出处，审定知识卡"), unsafe_allow_html=True)

st.markdown('<div class="section-title">为什么更顺手</div>', unsafe_allow_html=True)
features = [
    ui.feature_card("🧭", "出处有标记", "有原文出处的卡片会点亮来源；待核验内容明确标出，不冒充指南。"),
    ui.feature_card("🩻", "大家共建模板", "102 个病种只是框架；选一个入口，喂自己的指南生成草稿。"),
    ui.feature_card("📖", "边填写边学", "填 PSA 时顺手弄懂它和前列腺癌的关系、怎么记录、易错点。"),
    ui.feature_card("📝", "先看样稿", "示例样稿展示完整长相；也可直接改草稿，再一键回填表单。"),
]
st.markdown(f'<div class="feature-grid">{"".join(features)}</div>', unsafe_allow_html=True)

st.markdown('<div class="section-title">推荐流程</div>', unsafe_allow_html=True)
st.markdown(
    ui.workflow_steps(["选科室", "选病种", "上传指南", "AI 通读", "草稿审核", "填写病历"]),
    unsafe_allow_html=True,
)
st.caption("已有共享模板可直接进入「模板生成」；没有模板的病种，从「上传指南」开始创建。")
