# -*- coding: utf-8 -*-
"""统一视觉设计系统：浅蓝白主题、语义字体与轻量引导组件。"""

import html

import streamlit as st


BRAND = "#2F6FED"
BRAND_STRONG = "#1E5FD6"
BG_SOFT = "#F6F9FE"
BG_TINT = "#EDF4FE"
BORDER = "#D9E7F8"
TEXT = "#1F2937"
MUTED = "#6B7280"

FONT_SANS = '"Noto Sans SC", "Microsoft YaHei", "PingFang SC", sans-serif'
FONT_RECORD = '"Noto Serif SC", "SimSun", "Songti SC", serif'
FONT_DATA = '"Consolas", "Cascadia Mono", "JetBrains Mono", monospace'
FONT_QUOTE = '"KaiTi", "STKaiti", "楷体", serif'


GLOBAL_CSS = """
<style>
:root {
  --brand: #2F6FED;
  --brand-strong: #1E5FD6;
  --bg: #FFFFFF;
  --bg-soft: #F6F9FE;
  --bg-tint: #EDF4FE;
  --border: #D9E7F8;
  --text: #1F2937;
  --muted: #6B7280;
  --success: #16A34A;
  --warning: #D97706;
  --danger: #DC2626;
}

html, body, [class*="css"] {
  font-family: "Noto Sans SC", "Microsoft YaHei", "PingFang SC", sans-serif;
  color: var(--text);
}

[data-testid="stAppViewContainer"] {
  background: var(--bg);
}

[data-testid="stHeader"] {
  background: transparent;
}

[data-testid="stSidebar"] {
  background: var(--bg-soft);
  border-right: 1px solid var(--border);
}

h1, h2, h3, h4, h5, h6 {
  color: var(--text);
  font-family: "Noto Sans SC", "Microsoft YaHei", "PingFang SC", sans-serif;
}

a {
  color: var(--brand);
}

[data-testid="stButton"] button {
  border-radius: 10px;
  border: 1px solid var(--border);
  font-family: "Noto Sans SC", "Microsoft YaHei", "PingFang SC", sans-serif;
  transition: all 0.15s ease;
}

[data-testid="stButton"] button[kind="primary"] {
  background: var(--brand);
  border-color: var(--brand);
  color: #FFFFFF;
}

[data-testid="stButton"] button[kind="primary"]:hover {
  background: var(--brand-strong);
  border-color: var(--brand-strong);
  color: #FFFFFF;
}

[data-testid="stButton"] button:hover {
  border-color: var(--brand);
  color: var(--brand);
}

[data-testid="stTextInput"] input,
[data-testid="stTextArea"] textarea,
[data-testid="stNumberInput"] input {
  border-radius: 10px;
}

[data-testid="stTextArea"] textarea {
  font-family: "Noto Serif SC", "SimSun", "Songti SC", serif;
  line-height: 1.8;
}

[data-testid="stNumberInput"] input {
  font-family: "Consolas", "Cascadia Mono", "JetBrains Mono", monospace;
}

[data-testid="stMetric"] {
  background: var(--bg-soft);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 14px 16px;
}

[data-testid="stMetricValue"] {
  color: var(--brand);
  font-family: "Consolas", "Cascadia Mono", "JetBrains Mono", monospace;
}

[data-testid="stExpander"] {
  border: 1px solid var(--border);
  border-radius: 12px;
  background: var(--bg);
}

[data-testid="stVerticalBlockBorderWrapper"] {
  border-radius: 12px;
  border-color: var(--border);
  background: var(--bg);
}

[data-testid="stAlert"] {
  border-radius: 12px;
}

.page-header {
  padding: 2px 0 18px;
  margin-bottom: 18px;
  border-bottom: 1px solid var(--border);
}

.page-title {
  font-size: 2rem;
  font-weight: 700;
  color: var(--text);
  line-height: 1.25;
}

.page-subtitle {
  margin-top: 6px;
  color: var(--muted);
  font-size: 1rem;
}

.side-brand {
  padding: 10px 8px 14px;
}

.side-logo {
  font-size: 1.8rem;
  line-height: 1;
}

.side-name {
  margin-top: 6px;
  font-weight: 700;
  color: var(--text);
}

.side-tag {
  margin-top: 2px;
  color: var(--muted);
  font-size: 0.82rem;
}

.section-box {
  background: var(--bg-tint);
  border-left: 4px solid var(--brand);
  padding: 8px 12px;
  border-radius: 8px;
  font-weight: 700;
  color: #163A73;
  margin: 16px 0 8px;
}

.scope-callout {
  background: var(--bg-tint);
  border: 1px solid var(--border);
  border-left: 4px solid var(--brand);
  color: #163A73;
  padding: 10px 12px;
  border-radius: 10px;
  font-weight: 600;
  margin: 8px 0 6px;
}

.qtitle {
  font-weight: 600;
  color: var(--text);
  cursor: help;
  border-bottom: 1px dashed #9CA3AF;
  position: relative;
  display: inline-block;
}

.qtitle:hover::after {
  content: attr(data-tip);
  position: absolute;
  left: 0;
  top: 130%;
  width: 280px;
  background: #111827;
  color: #F9FAFB;
  padding: 8px 10px;
  border-radius: 8px;
  font-size: 13px;
  font-weight: 400;
  line-height: 1.5;
  white-space: normal;
  z-index: 9999;
  box-shadow: 0 4px 14px rgba(0, 0, 0, 0.22);
}

.req-badge {
  display: inline-block;
  margin-left: 6px;
  padding: 1px 7px;
  border-radius: 10px;
  font-size: 12px;
  font-weight: 700;
  vertical-align: 1px;
}

.req-badge.req {
  background: #FEE2E2;
  color: #B91C1C;
}

.req-badge.opt {
  background: #E5E7EB;
  color: #4B5563;
}

.req-badge.cond {
  background: #DBEAFE;
  color: #1D4ED8;
}

.font-quote {
  font-family: "KaiTi", "STKaiti", "楷体", serif;
  color: #334155;
}

.font-data {
  font-family: "Consolas", "Cascadia Mono", "JetBrains Mono", monospace;
}

.workflow-steps {
  display: flex;
  flex-wrap: wrap;
  gap: 10px 18px;
  margin: 12px 0;
}

.workflow-step {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  background: var(--bg-soft);
  border: 1px solid var(--border);
  border-radius: 999px;
  padding: 7px 14px 7px 8px;
  color: var(--text);
  font-weight: 600;
}

.workflow-step .step-index {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 24px;
  height: 24px;
  border-radius: 50%;
  background: var(--brand);
  color: #FFFFFF;
  font-size: 12px;
  font-family: "Consolas", "Cascadia Mono", "JetBrains Mono", monospace;
}

.guide-pill {
  display: inline-block;
  background: var(--bg-tint);
  color: #163A73;
  border: 1px solid var(--border);
  border-radius: 999px;
  padding: 4px 12px;
  font-size: 0.88rem;
  font-weight: 600;
}

.breadcrumb {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  color: var(--muted);
  font-size: 0.9rem;
  margin: 4px 0 16px;
}

.breadcrumb .crumb-current {
  color: var(--brand);
  font-weight: 700;
}

.breadcrumb .crumb-sep {
  color: #B6C6DE;
}

.progress-card {
  background: var(--bg-soft);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 14px 16px;
  margin: 10px 0 14px;
  position: relative;
  z-index: 50;
}

/* sticky 必须挂到 Streamlit 的元素容器上，卡片自身被短父容器限制，滚不动。 */
[data-testid="stElementContainer"]:has(.progress-card) {
  position: sticky;
  top: 3.25rem;
  z-index: 50;
  background: var(--bg);
  border-radius: 12px;
}

.sample-banner {
  background: #FFF7E6;
  color: #8A4B08;
  border: 1px solid #F5D49A;
  border-radius: 10px;
  padding: 9px 12px;
  margin: 8px 0 10px;
  font-size: 0.88rem;
  font-weight: 700;
  line-height: 1.55;
}

/* 正式展示不露出 Streamlit 的 Deploy / 开发者菜单。 */
[data-testid="stAppDeployButton"], [data-testid="stMainMenu"] {
  display: none !important;
}

@media (max-width: 700px) {
  [data-testid="stElementContainer"]:has(.progress-card) {
    position: relative;
    top: auto;
  }
}

.progress-card .progress-title {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  margin-bottom: 8px;
  font-weight: 700;
  color: var(--text);
}

.progress-card .progress-count {
  color: var(--brand);
  font-family: "Consolas", "Cascadia Mono", "JetBrains Mono", monospace;
}

.progress-track {
  background: #E5E7EB;
  height: 8px;
  border-radius: 999px;
  overflow: hidden;
}

.progress-fill {
  height: 100%;
  background: var(--brand);
  border-radius: 999px;
  transition: width 0.25s ease;
}

.progress-note {
  margin-top: 8px;
  color: var(--muted);
  font-size: 0.86rem;
}

.field-error {
  color: var(--danger);
  font-size: 0.82rem;
  margin: -4px 0 8px;
}

.hero-eyebrow {
  display: inline-block;
  background: var(--bg-tint);
  color: var(--brand);
  border: 1px solid var(--border);
  border-radius: 999px;
  padding: 5px 12px;
  font-size: 0.82rem;
  font-weight: 700;
  letter-spacing: 0.02em;
}

.hero-title {
  margin: 14px 0 8px;
  font-size: 2.6rem;
  line-height: 1.2;
  font-weight: 800;
  color: var(--text);
}

.hero-sub {
  max-width: 620px;
  color: var(--muted);
  font-size: 1.05rem;
  line-height: 1.7;
  margin: 10px 0 18px;
}

.hero-illustration {
  display: flex;
  justify-content: center;
  align-items: center;
  padding: 12px;
}

.hero-illustration svg {
  width: 100%;
  max-width: 560px;
  height: auto;
}

.section-title {
  margin: 28px 0 4px;
  font-size: 1.35rem;
  font-weight: 800;
  color: var(--text);
}

.section-sub {
  color: var(--muted);
  margin: 4px 0 14px;
}

.feature-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
  gap: 12px;
}

.feature-card {
  background: var(--bg-soft);
  border: 1px solid var(--border);
  border-radius: 14px;
  padding: 16px;
}

.feature-card .feature-icon {
  width: 40px;
  height: 40px;
  border-radius: 11px;
  background: var(--bg-tint);
  color: var(--brand);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.25rem;
  margin-bottom: 10px;
}

.feature-card .feature-name {
  font-weight: 700;
  color: var(--text);
  margin-bottom: 4px;
}

.feature-card .feature-desc {
  color: var(--muted);
  font-size: 0.88rem;
  line-height: 1.55;
}

.audience-card {
  background: var(--bg);
  border: 1px solid var(--border);
  border-radius: 14px;
  padding: 16px;
  text-align: center;
}

.audience-card .audience-icon {
  font-size: 1.5rem;
}

.audience-card .audience-name {
  margin-top: 8px;
  font-weight: 700;
  color: var(--text);
}

.audience-card .audience-desc {
  margin-top: 4px;
  color: var(--muted);
  font-size: 0.84rem;
  line-height: 1.5;
}

.help-step {
  display: flex;
  gap: 10px;
  align-items: flex-start;
  margin: 8px 0;
}

.help-step .help-index {
  flex: 0 0 26px;
  height: 26px;
  border-radius: 50%;
  background: var(--bg-tint);
  color: var(--brand);
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 800;
  font-family: "Consolas", "Cascadia Mono", "JetBrains Mono", monospace;
}

.help-step .help-text {
  color: var(--text);
  line-height: 1.6;
}
</style>
"""


def inject_css():
    st.markdown(GLOBAL_CSS, unsafe_allow_html=True)


def page_header(icon: str, title: str, caption: str = ""):
    st.markdown(
        f'<div class="page-header"><div class="page-title">{html.escape(icon)} {html.escape(title)}</div>'
        f'<div class="page-subtitle">{html.escape(caption)}</div></div>',
        unsafe_allow_html=True,
    )


def section_header(name: str) -> str:
    return f'<div class="section-box">{html.escape(name)}</div>'


def workflow_steps(steps) -> str:
    parts = []
    for index, step in enumerate(steps, start=1):
        parts.append(
            f'<span class="workflow-step"><span class="step-index">{index}</span>{html.escape(step)}</span>'
        )
    return f'<div class="workflow-steps">{"".join(parts)}</div>'


def guide_pill(text: str) -> str:
    return f'<span class="guide-pill">{html.escape(text)}</span>'


def breadcrumb(parts) -> str:
    items = []
    for index, part in enumerate(parts):
        if index:
            items.append('<span class="crumb-sep">/</span>')
        if index == len(parts) - 1:
            items.append(f'<span class="crumb-current">{html.escape(part)}</span>')
        else:
            items.append(f'<span>{html.escape(part)}</span>')
    return f'<div class="breadcrumb">{"".join(items)}</div>'


def progress_header(done: int, total: int, note: str = "") -> str:
    percent = int(round(done / total * 100)) if total else 0
    note_html = f'<div class="progress-note">{html.escape(note)}</div>' if note else ""
    return (
        f'<div class="progress-card">'
        f'<div class="progress-title"><span>病历填写进度</span>'
        f'<span class="progress-count">{done} / {total} · {percent}%</span></div>'
        f'<div class="progress-track"><div class="progress-fill" style="width:{percent}%"></div></div>'
        f"{note_html}</div>"
    )


def feature_card(icon: str, name: str, desc: str) -> str:
    return (
        f'<div class="feature-card"><div class="feature-icon">{html.escape(icon)}</div>'
        f'<div class="feature-name">{html.escape(name)}</div>'
        f'<div class="feature-desc">{html.escape(desc)}</div></div>'
    )


def audience_card(icon: str, name: str, desc: str) -> str:
    return (
        f'<div class="audience-card"><div class="audience-icon">{html.escape(icon)}</div>'
        f'<div class="audience-name">{html.escape(name)}</div>'
        f'<div class="audience-desc">{html.escape(desc)}</div></div>'
    )


def help_step(index: int, text: str) -> str:
    return (
        f'<div class="help-step"><div class="help-index">{index}</div>'
        f'<div class="help-text">{html.escape(text)}</div></div>'
    )


def hero_illustration() -> str:
    return """
<div class="hero-illustration">
<svg viewBox="0 0 640 520" role="img" aria-label="病历模板智能生成平台插画" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="bgGrad" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#EDF4FE"/>
      <stop offset="1" stop-color="#D9E7F8"/>
    </linearGradient>
    <linearGradient id="blueGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#2F6FED"/>
      <stop offset="1" stop-color="#1E5FD6"/>
    </linearGradient>
    <filter id="shadow" x="-20%" y="-20%" width="140%" height="140%">
      <feDropShadow dx="0" dy="12" stdDeviation="16" flood-color="#1E3A8A" flood-opacity="0.14"/>
    </filter>
  </defs>
  <circle cx="510" cy="82" r="150" fill="#EAF2FD"/>
  <circle cx="110" cy="440" r="130" fill="#EAF2FD"/>
  <rect x="96" y="78" width="448" height="348" rx="34" fill="#FFFFFF" filter="url(#shadow)"/>
  <rect x="96" y="78" width="448" height="88" rx="34" fill="url(#blueGrad)"/>
  <rect x="96" y="132" width="448" height="34" fill="url(#blueGrad)"/>
  <circle cx="144" cy="122" r="18" fill="#FFFFFF" fill-opacity="0.24"/>
  <circle cx="190" cy="122" r="18" fill="#FFFFFF" fill-opacity="0.24"/>
  <rect x="286" y="108" width="220" height="22" rx="11" fill="#FFFFFF" fill-opacity="0.92"/>
  <rect x="144" y="200" width="150" height="160" rx="20" fill="#F6F9FE" stroke="#D9E7F8"/>
  <rect x="166" y="228" width="104" height="13" rx="6" fill="#C7D9F2"/>
  <rect x="166" y="258" width="104" height="13" rx="6" fill="#C7D9F2"/>
  <rect x="166" y="288" width="76" height="13" rx="6" fill="#C7D9F2"/>
  <circle cx="196" cy="330" r="16" fill="#2F6FED" fill-opacity="0.14"/>
  <path d="M186 330l7 7 14-15" fill="none" stroke="#2F6FED" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>
  <rect x="326" y="200" width="176" height="104" rx="18" fill="#F6F9FE" stroke="#D9E7F8"/>
  <circle cx="352" cy="226" r="9" fill="#2F6FED"/>
  <rect x="372" y="220" width="110" height="11" rx="5" fill="#C7D9F2"/>
  <rect x="352" y="250" width="126" height="10" rx="5" fill="#D9E7F8"/>
  <rect x="352" y="270" width="98" height="10" rx="5" fill="#D9E7F8"/>
  <rect x="326" y="320" width="176" height="40" rx="14" fill="#2F6FED"/>
  <path d="M374 340h44" stroke="#FFFFFF" stroke-width="4" stroke-linecap="round"/>
  <path d="M392 330l-8 8 8 8 8-8-8-8z" fill="#FFFFFF"/>
  <path d="M470 176c34 0 44 28 44 48v54c0 30-10 48-44 48s-44-18-44-48v-54c0-20 10-48 44-48z" fill="none" stroke="#2F6FED" stroke-width="14" stroke-linecap="round"/>
  <circle cx="470" cy="314" r="18" fill="#2F6FED"/>
  <circle cx="470" cy="314" r="7" fill="#FFFFFF"/>
  <path d="M96 166h448" stroke="#FFFFFF" stroke-opacity="0.3" stroke-width="2"/>
</svg>
</div>
"""
