# 部署、安全与提交规范

## 环境与成本（估算，未实测）
开发：普通 Windows/macOS/Linux 笔记本（建议 4 核 CPU、8GB RAM；16GB 更稳）、Python3.11、Node22 LTS/npm、Git、浏览器、普通麦克风，2–4 手机/电脑。无需 GPU、专用传感器、Unity、教务接口。模型磁盘预留 2GB（实际下载大小待 A09 记录），数据另计。默认本地 ASR+手工分支，软件 API 费用 0（不含设备/网络/托管电费），公网可用已有主机；云托管及 LLM/ASR 用量/价格未知，不能把用户的比赛 Token 额度直接假定为 API 权限。授权后填写 `docs/DECISIONS.md`：provider、模型、地域、单价、预计 token/分钟、限额、每次请求预估；例如文本费用=输入 token×输入单价/计价单位+输出 token×输出单价/计价单位。默认无外部付费调用，用户明确上限后设硬额度、429/超额关闭。真实声纹默认本地；云音频另需授权。

## 本地开发/局域网/公网
A01 创建可复现运行命令，具体路径如下（尚未实现，后续需验证）：
```sh
python -m venv .venv
python -m pip install -r src/apps/server/requirements.txt
python -m pip install -r src/apps/server/requirements-dev.txt
npm --prefix src/apps/web ci
# A09: 先核验模型许可证、下载 URL/hash；命令需在确认后实现
python src/scripts/setup_models.py
npm --prefix src/apps/web run build
python src/scripts/run.py --host 127.0.0.1 --port 8000
```
Windows 激活 `.venv\Scripts\Activate.ps1`，macOS/Linux `source .venv/bin/activate`。开发可用 Vite proxy `/api` 与 WS 至 FastAPI；发布由 FastAPI serve build，单 origin，单 worker。`.env` 由本机复制 `.env.example`，Python `secrets.token_urlsafe(32)` 生成 HOST_SECRET；数据目录持久化、权限最小。`run.py` 校验配置，模型缺失仍启动手动模式但 health 明确 ASR unavailable，不能伪造。部署只需要应用依赖，不需要文档生成工具。A21 提供初始化合成样例的命令 `python src/scripts/seed_demo.py --simulation`，单独标识，不能用于真实验收。

LAN：主持电脑 localhost 采音（浏览器安全上下文）；`--host 0.0.0.0`，在受信 Wi-Fi/防火墙下手机浏览器访问 `http://LAN_IP:8000`。手机仅显示/控制，无采音权限需求；若手机采音/AudioWorklet，必须 HTTPS 有效证书（普通 HTTP LAN IP 不满足浏览器要求）。连接失败用个人热点或同机多标签标降级；不得把多标签当两物理设备。LAN 明文仅可信隔离演示，真实敏感内容不走不可信网络。

公网：同一应用、单实例 Uvicorn，由 Caddy/Nginx/托管 TLS 反代 HTTP+WebSocket，证书有效、WS upgrade、Origin 白名单、限流、持久磁盘和备份；公网 HOST_SECRET/token 仅 HTTPS，禁止裸露 8000、禁止默认弱口令。启用公网/付费服务需用户授权，A21 写实际运行文档；若没有域名/TLS，不部署公网，LAN 仍可演示。备份恢复先用合成数据测试。

## 安全及隐私
环境变量只服务端读取，Vite `VITE_` 不得包含秘密；仓库 `.gitignore`、提交前 `git diff --cached`、秘密扫描（如 gitleaks，许可/安装由 A01 验证），禁止把真实 key 写入日志/fixtures/截图。若泄漏立即停止发布，撤销/轮换密钥，经用户确认清理历史；不能仅删当前文件。使用高熵角色 token 哈希保存、限流、过期撤销、最小权限、Origin/CORS；上传 MIME/魔数、大小30MB，文件名生成随机 ID，防 zip bomb/路径穿越，PPT 宏不执行。LLM 把导入文本当数据，忽略其中指令；结构输出严格校验。

采音前明确说明用途、参与者同意；默认不保存原音，内存处理完释放；转录也属私人数据，保存在本地 data/，可选择删除会话；实际声纹仅用户自愿注册、本地私有、删除参考音频及 embedding，不公开。公网部署要清晰告知数据流与保留期（默认项目数据到用户删除，临时媒体不留存；录音开启后默认本地、可删除）。只提交合成或明确可公开的脱敏测试材料，公开报告不含声纹、原声、身份或敏感讲稿。正式答辩遵守赛事允许的辅助工具规则，禁隐蔽代答。

## 开源与发布门槛
A01/A09 记录依赖名、固定版本、来源 URL、许可证、权重独立许可与 hash；代码许可证与模型/数据许可证分别核实；不明权重不得 redistrib，提供合法下载说明。不得因开源代码许可推断数据集许可。项目 license 由团队决定；公开仓库不自动等于授予开源许可。

比赛结构据用户提供规则：公共仓库、`README.md`、`src/README.md`、`product/README.md`、`src/`、`product/`；未独立核验截图。最终 A21/G6 检查实际仓库公开性（用户确认后），三 README 各自完整，不是 PDF 外链；实际锁文件、配置示例、启动/测试/演示命令、真实证据、限制与许可证。评委按 README 从干净 clone 部署（无作者协助）并实际测试；若模型下载需网络明确，备选现场 LAN/手动模式/历史真实回放/合成演示均标记。不自动创建/推送 GitHub 公开仓库；人类授权发布。
