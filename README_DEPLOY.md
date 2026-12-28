# 病历模板学习平台 · 云端部署说明

公开演示：<https://medguide-learning.streamlit.app>  
源码仓库：<https://github.com/judy20221342014/guideline-medical-record-platform>

## 当前版本（个人使用对所有人开放）

- Streamlit Community Cloud，主文件 `app.py`，Python 3.11，分支 `main`。
- 登录页支持 **登录 / 注册新账号**。访客可设置用户名、显示名、密码（至少10位）并勾选教学科研用途说明；密码以 PBKDF2-SHA256（260,000 次迭代、随机盐）哈希保存，不存明文。
- 自助注册默认 `learner`（学习者）。**学习者已经可以上传自己的指南、归档到自己的私有目录、使用自己的 DeepSeek Key 生成/更新自己的工作区草稿，不会影响别人的文件。** 不再需要“贡献者”才能用个人上传生成。
- 个人指南目录：`data/我的指南/<登录用户名>/<科室>/<病种>/指南/`；个人草稿：`data/工作区/<登录用户名>/<病种>/`。上传文件只能由本人在资料库删除，删除移到本人私有回收站目录。平台原有的 `data/资料库/` 作为只读参考指南，可在“用平台参考指南生成”时使用，不能在个人页面删除或修改。
- 共享模板发布仍由 `reviewer`（审核人）或 `admin` 完成。`contributor`（贡献者）是旧版兼容角色，新账号不再需要分配；授权界面只提供学习者、审核人、管理员。
- 管理员 `zh_admin`，明文密码不写入本仓库；所有者凭据只保存在本地私有文件。公开访客可用自助注册账号或访客演示账号 `demo`。
- 当前云端 Secrets：`PLATFORM_AUTH_REQUIRED=true`、`PLATFORM_DISABLE_SERVER_KEY=true`、`PLATFORM_KEYRING_KEY=<随机主密钥>`。不要将真实 `DEEPSEEK_API_KEY` 或个人 Key 提交到仓库。
- 可选开关：`PLATFORM_ALLOW_REGISTRATION=false` 可关闭自助注册（改后需重启应用）。
- 个人上传生成需配置自己的 DeepSeek Key（设置 → 我的 DeepSeek API Key）。公开实例没有服务器公共兜底 Key，费用与额度由每个人使用自己的 Key 承担；模型 Key 信息不会回显明文。

## 重要：账号和数据持久性

当前账号、个人指南、个人 Key 的本地 JSON/加密文件保存在 Streamlit Community Cloud 的应用容器文件系统。**免费实例的文件系统是临时的**：休眠唤醒、重启、重部署或推送新提交后，运行期注册账号、上传的个人指南、生成的个人草稿可能丢失，恢复为 Git 仓库基线。因此当前灵活性适合短期试用。长期开放给多人之前，应把账号与个人数据迁移到外部持久数据库/对象存储（如 Supabase / Neon PostgreSQL），密钥放 Streamlit Cloud Secrets。不要把明文密码或密钥提交到 GitHub。

## 安全与边界

- 仅用于教学科研，不要输入真实患者隐私信息。
- 只有管理员可见成员管理、角色调整、重置密码、服务器公共兜底 Key；管理员看不到成员个人 Key 明文。
- 当前没有邮件验证、登录限流或自助找回密码；忘记密码由管理员重置。公开大规模使用前建议补上。
- 修改步骤：改代码 → 本地测试 → 推送 GitHub `main` → 等待自动重新部署（必要时 Reboot）→ 验证公网页面。
