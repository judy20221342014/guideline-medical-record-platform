# -*- coding: utf-8 -*-
import sys
from pathlib import Path

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src import auth, keyvault, llm, ui


identity = auth.require_role("learner", "访问个人设置")
username = identity["username"]
is_admin = auth.has_role(identity, "admin")

ui.page_header(
    "⚙️",
    "设置",
    "每个人用自己的 DeepSeek Key：在各自账号下填写、测试和替换；管理员只额外负责公共兜底 Key 与成员管理。",
)

# ---------- 所有人：自己的模型 Key ----------
st.markdown("### 我的 DeepSeek API Key")
own_key = ""
try:
    own_key = keyvault.get_user_key(username)
except Exception:
    own_key = ""
key_source = llm.api_key_source(username)

if own_key:
    st.success("已为当前账号安全保存个人 Key。上传指南、AI 通读和自动补出处都会优先使用你自己的 Key。")
    st.caption("保存方式：服务器端 AES-256-GCM 加密，按登录用户名隔离；页面不回显 Key，管理员也看不到你的明文。")
elif key_source == "server":
    st.info("你还没有设置个人 Key，目前会使用管理员配置的服务器公共 Key 兜底。建议填入自己的 Key，费用与额度由自己掌控。")
else:
    st.warning("还没有可用的 DeepSeek Key。请在下方填写自己的 Key，测试通过并保存后才能让 AI 通读新指南。")

if identity.get("demo"):
    st.caption("当前是本地演示模式：Key 保存在本机 data/系统/ 的加密文件中，归属为侧栏“当前用户”。切换用户名会对应不同保险箱；公网使用时请启用登录。")

with st.form("personal_key_form", clear_on_submit=True):
    entered_key = st.text_input(
        "填写或替换我的 DeepSeek API Key",
        type="password",
        placeholder="sk-...",
        autocomplete="off",
        help="只提交到当前服务器用于调用 DeepSeek；不会写入代码、URL 或页面文字。",
    )
    save_col, test_col = st.columns(2)
    with save_col:
        save_key = st.form_submit_button("测试并保存到我的账号", type="primary", use_container_width=True)
    with test_col:
        test_key = st.form_submit_button("只测试，不保存", use_container_width=True)

if save_key or test_key:
    candidate = (entered_key or "").strip()
    if not candidate:
        st.error("请先输入你的 DeepSeek API Key。")
    else:
        with st.spinner("正在向 DeepSeek 验证这个 Key…"):
            ok, message = llm.test_key(candidate)
        if not ok:
            st.error(f"Key 验证失败：{message}")
        elif save_key:
            try:
                keyvault.save_user_key(username, candidate)
                st.success("验证通过，已加密保存到你的账号。")
                st.rerun()
            except Exception as exc:
                st.error(f"保存失败：{exc}")
        else:
            st.success("Key 验证通过；本次没有保存。需要使用时请点「测试并保存到我的账号」。")

if own_key:
    if st.button("删除我的个人 Key", use_container_width=False):
        keyvault.delete_user_key(username)
        st.success("已删除你的个人 Key。" + ("之后会使用服务器公共 Key 兜底。" if llm.load_server_api_key() else "当前没有兜底 Key，AI 功能将暂停。"))
        st.rerun()
    updated_at = keyvault.key_updated_at(username)
    if updated_at:
        st.caption("保存时间：" + updated_at)

with st.expander("管理员：如何配置服务器公共兜底 Key（可选）", expanded=False):
    st.markdown(
        "每个人都可以用自己的 Key；服务器公共 Key 只作为未配置个人 Key 时的可选兜底，不再强制所有人共用。"
    )
    st.code(
        "$env:DEEPSEEK_API_KEY = '服务器公共 Key（可选）'\n"
        "python -m streamlit run app.py",
        language="powershell",
    )
    st.markdown(
        "也可在 Streamlit Secrets 或本机 `.streamlit/secrets.toml` 中设置 `DEEPSEEK_API_KEY`。"
        "真实 Key 不入库、不截图；若泄露请立即到 DeepSeek 开放平台撤销。"
    )
    st.caption("建议生产部署同时设置 `PLATFORM_KEYRING_KEY`（高强度随机串），用于加密成员个人 Key。未设置时本机会自动生成随机主密钥文件。")

# ---------- 仅管理员：服务器公共 Key 状态 + 成员管理 ----------
if not is_admin:
    st.caption("如需上传或发布共享模板，请联系管理员调整角色。")
    st.stop()

st.markdown("---")
st.markdown("### 服务器公共 Key（仅管理员可见）")
server_key = llm.load_server_api_key()
if server_key:
    st.success("已配置服务器公共 Key。只有未设置个人 Key 的成员才会使用它，页面不显示任何密钥片段。")
    if st.button("测试服务器公共 Key 连接", use_container_width=False):
        with st.spinner("正在连接 DeepSeek…"):
            ok, message = llm.test_key(server_key)
        if ok:
            st.success("连接正常。")
        else:
            st.error(f"连接失败：{message}")
else:
    st.info("未配置服务器公共 Key。每个人只需在各自的「设置」里保存自己的 Key 即可正常使用。")

st.markdown("---")
st.markdown("### 成员与角色")
st.caption("新访客可在登录页选择「注册新账号」，自行设置用户名和密码，初始角色固定为学习者。学习者已经可以上传自己的指南并生成个人工作区草稿；审核人、管理员只能由管理员在这里调整。")
if auth.auth_required():
    st.success("登录与角色权限已启用。")
else:
    st.warning(
        "当前是本地演示模式：账号可预先创建，但只有设置 `PLATFORM_AUTH_REQUIRED=true` 并重启后，登录和角色隔离才真正生效。"
    )

with st.expander("角色能做什么", expanded=False):
    for role in auth.ASSIGNABLE_ROLES:
        st.markdown(f"- **{auth.ROLE_LABELS[role]}**：{auth.ROLE_DESCRIPTIONS[role]}")
    st.caption("个人上传、AI 生成自己的草稿是每个登录用户都能使用的能力，不需要申请贡献者。审核人负责把可信草稿发布到共享库；当前尚未强制“作者≠审核人”。")

if auth.auth_required():
    st.caption("账号保存在当前服务器实例的 data/系统/users.json。Streamlit Community Cloud 免费实例重启或重部署可能丢失运行期新注册账号；如需长期保存，请接入外部数据库并定期备份。")

try:
    users = auth.list_users()
except Exception as exc:
    st.error(f"读取账号数据失败：{exc}")
    users = []

if users:
    rows = [
        {
            "用户名": user["username"],
            "显示名称": user.get("display_name", ""),
            "角色": auth.ROLE_LABELS.get(user.get("role", ""), user.get("role", "")),
            "状态": "启用" if user.get("active", True) else "停用",
            "已存个人 Key": "是" if keyvault.has_user_key(user["username"]) else "否",
            "创建时间": user.get("created_at", ""),
        }
        for user in users
    ]
    st.dataframe(rows, use_container_width=True, hide_index=True)
else:
    st.caption("暂无账号。首次启用登录时，系统会引导创建管理员。")

with st.expander("新增成员", expanded=not users):
    with st.form("create_user_form", clear_on_submit=True):
        new_username = st.text_input("用户名", placeholder="2–24 位中文、字母、数字、_ 或 -")
        new_display = st.text_input("显示名称", placeholder="选填")
        new_password = st.text_input("初始密码（至少 10 位）", type="password")
        new_role = st.selectbox(
            "角色",
            list(auth.ASSIGNABLE_ROLES),
            index=0,
            format_func=lambda role: auth.ROLE_LABELS[role],
        )
        create_clicked = st.form_submit_button("创建账号", type="primary", use_container_width=True)
    if create_clicked:
        try:
            created = auth.create_user(new_username, new_password, new_role, new_display)
            st.success(f"已创建账号：{created['username']}（{auth.ROLE_LABELS[created['role']]}）")
            st.rerun()
        except auth.AuthError as exc:
            st.error(str(exc))

if users:
    with st.expander("调整成员角色或重置密码", expanded=False):
        target = st.selectbox(
            "选择成员",
            [user["username"] for user in users],
            format_func=lambda name: f"{name} · {next((u.get('display_name','') for u in users if u['username'] == name), '')}",
        )
        current_row = next((user for user in users if user["username"] == target), None)
        role_options = list(auth.ASSIGNABLE_ROLES)
        if current_row and current_row.get("role") not in role_options:
            role_options.append(current_row["role"])
        choice = st.selectbox(
            "新角色",
            role_options,
            index=role_options.index(current_row.get("role")) if current_row and current_row.get("role") in role_options else 0,
            format_func=lambda role: auth.ROLE_LABELS[role],
            key="role_update_choice",
        )
        if st.button("更新角色", use_container_width=True):
            try:
                auth.update_user(target, role=choice)
                st.success(f"已将 {target} 的角色更新为 {auth.ROLE_LABELS[choice]}。")
                st.rerun()
            except auth.AuthError as exc:
                st.error(str(exc))
        st.markdown("重置密码")
        reset_value = st.text_input("新密码（至少 10 位）", type="password", key="reset_member_password")
        if st.button("重置该成员密码", use_container_width=True):
            try:
                auth.reset_password(target, reset_value)
                st.success("密码已重置，请通过安全方式告知本人并提醒其尽快更换。")
            except auth.AuthError as exc:
                st.error(str(exc))

st.markdown("---")
st.markdown("### 公开部署前的最低安全清单")
st.markdown(
    "1. 设置 `PLATFORM_AUTH_REQUIRED=true` 并重启，完成管理员初始化后再发送链接。\n"
    "2. 只通过 HTTPS 反向代理对外提供访问，限制服务器文件权限并做好备份。\n"
    "3. 建议设置 `PLATFORM_KEYRING_KEY` 作为个人 Key 保险箱的服务器主密钥；每个成员在「设置」保存自己的 DeepSeek Key。\n"
    "4. 个人上传与 AI 生成对每个登录用户开放；只有可信的审核人和管理员可以发布共享版，成员管理仅管理员可见。\n"
    "5. 面向真实临床使用前，仍需完成合规评估、数据脱敏和审计要求。"
)
