# -*- coding: utf-8 -*-
"""本地账号、角色与API密钥边界。

默认是单人演示模式（不出登录页、身份可编辑）。公开部署时设置
PLATFORM_AUTH_REQUIRED=1 才会强制登录，并按角色隐藏/拦截页面。
账号保存在服务端 JSON 中，仅存 PBKDF2 密码摘要，不存明文密码。
"""

from __future__ import annotations

import base64
import functools
import hashlib
import hmac
import json
import os
import re
import secrets as py_secrets
import threading
from datetime import datetime
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_STORE = PROJECT_ROOT / "data" / "系统" / "users.json"
PBKDF2_ITERATIONS = 260_000
_STORE_LOCK = threading.RLock()

ROLE_LABELS = {
    "learner": "学习者",
    "contributor": "贡献者（旧版兼容）",
    "reviewer": "审核人",
    "admin": "管理员",
}
ROLE_RANK = {"learner": 10, "contributor": 20, "reviewer": 30, "admin": 40}
# 新授权界面只提供三种角色：普通学习者已可使用上传/AI生成等个人功能。
ASSIGNABLE_ROLES = ("learner", "reviewer", "admin")
ROLE_DESCRIPTIONS = {
    "learner": "所有登录用户的默认角色。可查看共享模板、上传自己的指南并用个人 Key 生成自己的工作区草稿；个人草稿仅自己可见。",
    "contributor": "旧版兼容角色，个人能力与学习者相同；新账号不再需要分配此角色。",
    "reviewer": "拥有学习者的全部个人能力，并可审核、编辑、发布共享模板。",
    "admin": "拥有审核人全部能力，并可管理成员角色、重置密码及服务器公共兜底 Key。",
}


class AuthError(ValueError):
    pass


def _secret(name: str, default: Any = None) -> Any:
    env_value = os.environ.get(name)
    if env_value is not None:
        return env_value
    try:
        import streamlit as st

        if name in st.secrets:
            return st.secrets[name]
    except Exception:
        pass
    return default


def _truthy(value: Any) -> bool:
    return str(value or "").strip().lower() in {"1", "true", "yes", "on"}


def auth_required() -> bool:
    return _truthy(_secret("PLATFORM_AUTH_REQUIRED", False))


def registration_enabled() -> bool:
    """是否允许访客自助注册；默认开启，可用 PLATFORM_ALLOW_REGISTRATION=false 关闭。"""
    return _truthy(_secret("PLATFORM_ALLOW_REGISTRATION", True))


def store_path() -> Path:
    override = os.environ.get("PLATFORM_USER_STORE")
    return Path(override) if override else DEFAULT_STORE


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _hash_password(password: str, salt: bytes | None = None) -> tuple[str, str]:
    salt = salt or py_secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS)
    return base64.b64encode(salt).decode("ascii"), base64.b64encode(digest).decode("ascii")


def valid_username(username: str) -> bool:
    return bool(re.fullmatch(r"[A-Za-z0-9_\-\u4e00-\u9fff]{2,24}", (username or "").strip()))


def _read_store(path: Path | None = None) -> dict:
    path = path or store_path()
    if not path.exists():
        return {"version": 1, "users": []}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("users"), list):
        raise AuthError("账号存储格式无效")
    return data


def _write_store(data: dict, path: Path | None = None) -> None:
    path = path or store_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    temp.replace(path)
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass


def _public_user(user: dict) -> dict:
    return {
        key: user.get(key, "")
        for key in ("username", "display_name", "role", "active", "created_at", "updated_at")
    }


def list_users(path: Path | None = None) -> list[dict]:
    return [_public_user(user) for user in _read_store(path).get("users", [])]


def _serialized(func):
    """同一进程内的账号写入串行化，避免两个同时注册互相覆盖。"""
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        with _STORE_LOCK:
            return func(*args, **kwargs)
    return wrapper


@_serialized
def create_user(
    username: str,
    password: str,
    role: str = "learner",
    display_name: str = "",
    path: Path | None = None,
) -> dict:
    username = (username or "").strip()
    if not valid_username(username):
        raise AuthError("用户名需为 2–24 位中文、字母、数字、下划线或短横线")
    if role not in ROLE_RANK:
        raise AuthError("未知角色")
    if len(password or "") < 10:
        raise AuthError("密码至少需要 10 位")
    if len(password or "") > 128:
        raise AuthError("密码过长")
    data = _read_store(path)
    if any(user.get("username", "").lower() == username.lower() for user in data["users"]):
        raise AuthError("用户名已存在")
    salt, password_hash = _hash_password(password)
    user = {
        "username": username,
        "display_name": (display_name or username).strip()[:40],
        "role": role,
        "active": True,
        "salt": salt,
        "password_hash": password_hash,
        "created_at": _now(),
        "updated_at": _now(),
    }
    data["users"].append(user)
    _write_store(data, path)
    return _public_user(user)


def register_user(username: str, password: str, display_name: str = "", path: Path | None = None) -> dict:
    """公开自助注册入口：只能创建学习者，不允许通过表单自选或提升角色。"""
    return create_user(username, password, "learner", display_name, path=path)


def authenticate(username: str, password: str, path: Path | None = None) -> dict | None:
    data = _read_store(path)
    username = (username or "").strip().lower()
    user = next((row for row in data["users"] if row.get("username", "").lower() == username), None)
    if not user or not user.get("active", True):
        # 对不存在的用户名也做一次等价计算，避免用响应时间探测账号是否存在。
        _hash_password(password or "")
        return None
    try:
        salt = base64.b64decode(user["salt"])
        expected = base64.b64decode(user["password_hash"])
    except Exception:
        return None
    actual = hashlib.pbkdf2_hmac("sha256", (password or "").encode("utf-8"), salt, PBKDF2_ITERATIONS)
    if not hmac.compare_digest(actual, expected):
        return None
    return _public_user(user)


@_serialized
def update_user(username: str, *, role: str | None = None, active: bool | None = None, display_name: str | None = None, path: Path | None = None) -> dict:
    data = _read_store(path)
    user = next((row for row in data["users"] if row.get("username", "").lower() == username.lower()), None)
    if not user:
        raise AuthError("账号不存在")
    if role is not None:
        if role not in ROLE_RANK:
            raise AuthError("未知角色")
        if user.get("role") == "admin" and role != "admin" and sum(1 for row in data["users"] if row.get("role") == "admin" and row.get("active", True)) <= 1:
            raise AuthError("不能降级最后一个管理员")
        user["role"] = role
    if active is not None:
        if not active and user.get("role") == "admin" and sum(1 for row in data["users"] if row.get("role") == "admin" and row.get("active", True)) <= 1:
            raise AuthError("不能停用最后一个管理员")
        user["active"] = bool(active)
    if display_name is not None:
        user["display_name"] = display_name.strip()[:40] or user.get("username", "")
    user["updated_at"] = _now()
    _write_store(data, path)
    return _public_user(user)


@_serialized
def reset_password(username: str, new_password: str, path: Path | None = None) -> None:
    if len(new_password or "") < 10:
        raise AuthError("密码至少需要 10 位")
    data = _read_store(path)
    user = next((row for row in data["users"] if row.get("username", "").lower() == username.lower()), None)
    if not user:
        raise AuthError("账号不存在")
    user["salt"], user["password_hash"] = _hash_password(new_password)
    user["updated_at"] = _now()
    _write_store(data, path)


def has_role(identity: dict | None, required: str) -> bool:
    if not identity:
        return False
    return ROLE_RANK.get(identity.get("role", ""), 0) >= ROLE_RANK.get(required, 999)


def role_label(identity: dict | None) -> str:
    return ROLE_LABELS.get((identity or {}).get("role", ""), "未登录")


def _login_screen(first_run: bool = False) -> None:
    import streamlit as st
    # 登出后的同一次会话里，Streamlit 可能暂时保留上一页导航；登录前直接隐藏。
    st.markdown(
        "<style>[data-testid='stSidebar'], [data-testid='stAppDeployButton'] {display:none !important;}</style>",
        unsafe_allow_html=True,
    )
    left, center, right = st.columns([1, 1.05, 1])
    with center:
        with st.container(border=True):
            st.markdown("## 🩺 病历模板学习平台")
            if first_run:
                st.info("首次启用登录：请先创建管理员账号。完成后即可用它登录，再添加其他成员。")
                with st.form("first_admin_form"):
                    username = st.text_input("管理员用户名", placeholder="例如：zhu_admin")
                    display_name = st.text_input("显示名称", placeholder="例如：朱老师")
                    password = st.text_input("密码（至少 10 位）", type="password")
                    confirm = st.text_input("再次输入密码", type="password")
                    submitted = st.form_submit_button("创建管理员账号", type="primary", use_container_width=True)
                if submitted:
                    if password != confirm:
                        st.error("两次输入的密码不一致。")
                    else:
                        try:
                            user = create_user(username, password, "admin", display_name)
                            st.session_state["auth_username"] = user["username"]
                            st.session_state["current_user"] = user["username"]
                            st.rerun()
                        except AuthError as exc:
                            st.error(str(exc))
                st.caption("请先在本机完成初始化，再把访问地址发给其他人。账号与哈希密码只保存在服务器的 data/系统/ 中。")
                return

            st.caption("请登录已有账号，或自助注册一个新账号。所有指南生成与发布权限都跟随账号角色。")
            login_tab, register_tab = st.tabs(["登录", "注册新账号"])
            with login_tab:
                with st.form("login_form"):
                    username = st.text_input("用户名", autocomplete="username", key="login_username")
                    password = st.text_input("密码", type="password", autocomplete="current-password", key="login_password")
                    submitted = st.form_submit_button("登录", type="primary", use_container_width=True)
                if submitted:
                    user = authenticate(username, password)
                    if user:
                        st.session_state["auth_username"] = user["username"]
                        st.session_state["current_user"] = user["username"]
                        st.rerun()
                    else:
                        st.error("用户名或密码不正确，或账号已停用。")
            with register_tab:
                if registration_enabled():
                    st.caption("注册后即可查看共享模板、上传自己的指南并用个人 Key 生成自己的工作区草稿，也可填写学习、查看原文出处。个人草稿仅自己可见；发布到共享库由审核人把关。")
                    with st.form("register_form"):
                        reg_username = st.text_input(
                            "设置用户名（2–24位中文、字母、数字、_ 或 -）",
                            autocomplete="username",
                            key="register_username",
                        )
                        reg_display = st.text_input("显示名称（选填）", key="register_display")
                        reg_password = st.text_input(
                            "设置密码（至少10位）", type="password", autocomplete="new-password", key="register_password"
                        )
                        reg_confirm = st.text_input(
                            "再次输入密码", type="password", autocomplete="new-password", key="register_confirm"
                        )
                        reg_consent = st.checkbox(
                            "我已知晓：本平台仅用于教学科研，不输入真实患者隐私信息。",
                            key="register_consent",
                        )
                        registered = st.form_submit_button("注册并登录", type="primary", use_container_width=True)
                    if registered:
                        if not reg_consent:
                            st.error("请先阅读并勾选教学科研用途说明。")
                        elif reg_password != reg_confirm:
                            st.error("两次输入的密码不一致。")
                        else:
                            try:
                                user = register_user(reg_username, reg_password, reg_display)
                            except AuthError as exc:
                                st.error(str(exc))
                            else:
                                st.session_state["auth_username"] = user["username"]
                                st.session_state["current_user"] = user["username"]
                                st.rerun()
                    st.caption("请记住自己设置的密码；当前版本未绑定邮箱，忘记密码需联系管理员重置。")
                else:
                    st.info("管理员已关闭自助注册。请联系管理员为你创建账号。")
            st.caption("仅供教学科研使用，请勿上传或输入真实患者隐私信息。")


def require_identity() -> dict:
    """返回当前身份；启用登录时为服务器校验过的会话身份。"""
    import streamlit as st
    from src import ui

    if not auth_required():
        username = st.session_state.get("current_user", "朱昊天")
        return {"username": username, "display_name": username, "role": "admin", "demo": True}

    ui.inject_css()
    try:
        users = list_users()
    except Exception as exc:
        st.error(f"无法读取账号数据：{exc}")
        st.stop()
    if not any(user.get("role") == "admin" and user.get("active", True) for user in users):
        _login_screen(first_run=True)
        st.stop()
    username = st.session_state.get("auth_username")
    if not username:
        _login_screen(first_run=False)
        st.stop()
    user = next((row for row in users if row.get("username") == username and row.get("active", True)), None)
    if not user:
        st.session_state.pop("auth_username", None)
        st.session_state.pop("current_user", None)
        st.warning("登录状态已失效，请重新登录。")
        _login_screen(first_run=False)
        st.stop()
    st.session_state["current_user"] = user["username"]
    return {**user, "demo": False}


def current_identity() -> dict | None:
    if auth_required():
        import streamlit as st

        username = st.session_state.get("auth_username")
        if not username:
            return None
        user = next((row for row in list_users() if row.get("username") == username and row.get("active", True)), None)
        return user
    import streamlit as st

    username = st.session_state.get("current_user", "朱昊天")
    return {"username": username, "display_name": username, "role": "admin", "demo": True}


def require_role(required: str, action: str = "访问此页面") -> dict:
    import streamlit as st

    identity = current_identity()
    if has_role(identity, required):
        return identity or {}
    st.error(f"当前账号（{role_label(identity)}）不能{action}。需要「{ROLE_LABELS.get(required, required)}」及以上角色。")
    st.info("如需上传或审核指南，请联系管理员调整账号角色。")
    if st.button("返回首页"):
        st.switch_page("src/pages/landing.py")
    st.stop()
    return {}


def logout() -> None:
    import streamlit as st

    # 清除登录身份以及可能含有上一位用户未归档指南的页面会话缓存。
    for key in (
        "auth_username", "current_user", "pending_upload", "last_guideline_txt",
        "lib_dept", "lib_category", "lib_disease",
    ):
        st.session_state.pop(key, None)
    st.rerun()
