# 病历模板学习平台 · 云端部署说明

公开演示：<https://medguide-learning.streamlit.app>  
源码仓库：<https://github.com/judy20221342014/guideline-medical-record-platform>

## 当前版本

- Streamlit Community Cloud，主文件 `app.py`，Python 3.11，分支 `main`。
- 登录页支持 **登录 / 注册新账号**。访客可设置用户名、显示名、密码（至少10位）并勾选教学科研用途说明；密码以 PBKDF2-SHA256（260,000 次迭代、随机盐）哈希保存，不存明文。
- 自助注册只能创建 `learner`（学习者），不能自选或提升角色。管理员在「设置 → 成员与角色」中决定是否把可信成员调整为 `contributor`（贡献者，可上传/AI生成草稿）或 `reviewer`（审核人，可审核发布）。
- 保留只读访客演示账号 `demo`，方便未注册时快速查看。管理员账号为 `zh_admin`，明文密码不写入本仓库；所有者凭据只保存在本地私有文件。
- 当前云端 Secrets：`PLATFORM_AUTH_REQUIRED=true`、`PLATFORM_DISABLE_SERVER_KEY=true`、`PLATFORM_KEYRING_KEY=<随机主密钥>`。不要将真实 `DEEPSEEK_API_KEY` 或个人 Key 提交到仓库。
- 可选开关：在 Streamlit Cloud Secrets 中设置 `PLATFORM_ALLOW_REGISTRATION=false` 可关闭自助注册（改后需重启应用）。

## 重要：账号持久性

当前账号及个人 Key 的本地 JSON/加密文件保存在 Streamlit Community Cloud 的应用容器文件系统。**免费实例的文件系统是临时的**：休眠唤醒、重启、重部署或推送新提交后，运行期新注册的账号可能丢失，恢复为 Git 仓库里的版本（当前为 `demo` 与 `zh_admin`）。因此当前自助注册适合短期试用，不应视为长期正式账号数据库。

长期开放注册前，建议把用户账户与个人数据迁移到外部持久数据库（如 Supabase / Neon PostgreSQL），密钥放 Streamlit Cloud Secrets；本仓库账号接口集中在 `src/auth.py`，可按现有函数契约替换后端。不要为了“持久化”把用户密码或明文令牌写进 GitHub。

## 安全与边界

- 仅用于教学科研，不要输入真实患者隐私信息。
- 自助注册不需要管理员批准即可使用只读学习者功能；贡献者/审核权限仍由管理员控制。管理员应只给可信成员升级角色，并提醒其保管好密码（当前没有邮件验证或自助找回密码；忘记密码由管理员重置）。
- 公开演示实例未配置服务器模型 Key，个人若需 AI 生成可自行在设置保存经过验证的 Key；公网演示默认只读学习者不能上传或发布。
- 修改步骤：改代码 → 本地测试 → 推送 GitHub `main` → 等待自动重新部署（必要时在 Streamlit Cloud 管理界面点 Reboot）→ 验证公网页面。
