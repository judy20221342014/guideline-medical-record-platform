# 云部署说明（Streamlit Community Cloud）

本目录是精简后的部署包，不包含本地管理员真实 Key、个人工作区或回收站。

## 上线前

1. 将本目录作为独立 GitHub 仓库根目录（或其中的文件上传到新仓库）。
2. Streamlit Community Cloud 新建 App，连接该仓库，Main file path 填 `app.py`。
3. 在 Advanced settings → Secrets 粘贴：

```toml
PLATFORM_AUTH_REQUIRED = "true"
PLATFORM_DISABLE_SERVER_KEY = "true"
PLATFORM_KEYRING_KEY = "请换成随机长字符串"
```

4. 部署后用已包含的演示账号登录：`demo` / `QhDemo-2026!`。角色是学习者，只能体验共享模板、知识卡、示例预览与教学草稿，不能上传或发布。
5. 如需开放 AI 上传生成，另建贡献者账号并在私聊中发放，或用管理员账号配置自己的 Key。不要将 `DEEPSEEK_API_KEY` 提交到仓库。

## 已知边界

- 云平台临时文件系统可能在重启/重部署后丢失用户新上传的指南草稿；只读演示不受影响。
- 正式生产请使用数据库/对象存储持久化，并替换演示密码。
- 本应用仅用于教学科研，请勿上传真实患者信息。
