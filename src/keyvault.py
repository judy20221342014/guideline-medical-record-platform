# -*- coding: utf-8 -*-
"""每位用户的 DeepSeek API Key 保险箱。

服务端用 AES-256-GCM 加密后按用户名保存；每个人只能解密并调用自己的 Key。
主密钥来自服务器环境变量 PLATFORM_KEYRING_KEY，未设置时在本机 data/系统/ 生成随机密钥文件。
本模块不向界面返回其他用户的 Key，也不把明文写入磁盘。
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import re
from datetime import datetime
from pathlib import Path
from typing import Any

from Crypto.Cipher import AES


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SYSTEM_DIR = PROJECT_ROOT / "data" / "系统"
KEY_FILE_NAME = "keyring.key"
STORE_FILE_NAME = "api_keys.json"


class KeyVaultError(ValueError):
    pass


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _master_secret() -> str:
    env_secret = os.environ.get("PLATFORM_KEYRING_KEY", "").strip()
    if env_secret:
        return env_secret
    try:
        import streamlit as st

        if "PLATFORM_KEYRING_KEY" in st.secrets and st.secrets["PLATFORM_KEYRING_KEY"]:
            return str(st.secrets["PLATFORM_KEYRING_KEY"]).strip()
    except Exception:
        pass
    return ""


def _master_key() -> bytes:
    """优先使用服务器密钥派生的 32 字节密钥，否则本机随机生成并保存。"""
    secret = _master_secret()
    if secret:
        return hashlib.sha256(secret.encode("utf-8")).digest()
    key_path = SYSTEM_DIR / KEY_FILE_NAME
    if not key_path.exists():
        SYSTEM_DIR.mkdir(parents=True, exist_ok=True)
        key_path.write_text(base64.urlsafe_b64encode(os.urandom(32)).decode("ascii"), encoding="ascii")
        try:
            os.chmod(key_path, 0o600)
        except OSError:
            pass
    try:
        key = base64.urlsafe_b64decode(key_path.read_text(encoding="ascii").strip().encode("ascii"))
    except Exception as exc:
        raise KeyVaultError("本机加密主密钥无法读取") from exc
    if len(key) != 32:
        raise KeyVaultError("本机加密主密钥长度无效")
    return key


def _store_path() -> Path:
    return SYSTEM_DIR / STORE_FILE_NAME


def _read_store() -> dict:
    path = _store_path()
    if not path.exists():
        return {"version": 1, "keys": {}}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {"version": 1, "keys": {}}
    if not isinstance(data.get("keys"), dict):
        data["keys"] = {}
    return data


def _write_store(data: dict) -> None:
    path = _store_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    temp.replace(path)
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass


def _validate_api_key(api_key: str) -> str:
    value = (api_key or "").strip()
    if len(value) < 10 or len(value) > 300 or not re.fullmatch(r"\S+", value):
        raise KeyVaultError("API Key 格式不正确")
    return value


def _aad(username: str) -> bytes:
    return ("medical-learning-platform:" + username.strip().lower()).encode("utf-8")


def save_user_key(username: str, api_key: str) -> None:
    username = (username or "").strip()
    if not username:
        raise KeyVaultError("当前用户无效")
    value = _validate_api_key(api_key)
    cipher = AES.new(_master_key(), AES.MODE_GCM, nonce=os.urandom(12))
    cipher.update(_aad(username))
    ciphertext, tag = cipher.encrypt_and_digest(value.encode("utf-8"))
    data = _read_store()
    data["keys"][username] = {
        "nonce": base64.b64encode(cipher.nonce).decode("ascii"),
        "ciphertext": base64.b64encode(ciphertext).decode("ascii"),
        "tag": base64.b64encode(tag).decode("ascii"),
        "updated_at": _now(),
    }
    _write_store(data)


def get_user_key(username: str) -> str:
    username = (username or "").strip()
    if not username:
        return ""
    record = _read_store().get("keys", {}).get(username)
    if not isinstance(record, dict):
        return ""
    try:
        cipher = AES.new(
            _master_key(),
            AES.MODE_GCM,
            nonce=base64.b64decode(record["nonce"]),
        )
        cipher.update(_aad(username))
        value = cipher.decrypt_and_verify(base64.b64decode(record["ciphertext"]), base64.b64decode(record["tag"]))
        return value.decode("utf-8")
    except Exception:
        return ""


def has_user_key(username: str) -> bool:
    return bool(get_user_key(username))


def delete_user_key(username: str) -> bool:
    username = (username or "").strip()
    data = _read_store()
    removed = data.get("keys", {}).pop(username, None) is not None
    if removed:
        _write_store(data)
    return removed


def list_users_with_keys() -> list[str]:
    return sorted(_read_store().get("keys", {}).keys())


def key_updated_at(username: str) -> str:
    record = _read_store().get("keys", {}).get((username or "").strip())
    return str(record.get("updated_at", "")) if isinstance(record, dict) else ""
