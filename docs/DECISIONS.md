# Decisions & source reconciliation

## 决策记录（初始 V4，待实际验证）
| ID | 决策 | 理由/约束 |
|---|---|---|
| D01 | src/ 下放 apps/packages/plugins/tests/scripts，三个 README | 用户提供比赛结构；未独立见截图。 |
| D02 | A 主干 M0–M4，PPT/PDF/LLM 自动编译移 M5，手工录入与已审分支先行 | 保留 V3 功能而解除首版导入/API 阻塞；M4 必须真实 ASR 与自动调度，不是手动 demo。 |
| D03 | Python FastAPI 单体、SQLite、React/Vite、本地 sherpa-onnx | 具体默认技术选型，非已安装；替换依据 ARCHITECTURE；本地优先避免付费/外传。 |
| D04 | 静态 provider/flags，保留 plugins 目录语义，不建设动态加载框架 | 原 V3 插件目标保留，基础实现不重复 B/C。 |
| D05 | JSON Schema v1，所有字段 required/nullable；seq 与结构 state_rev 分离；服务端单写入 | 防止实时转录/ACK 造成提案全失效，保持可重放；提案仍在结构更新、时效或硬约束变化时过期。 |
| D06 | 已开始段不自动换稿，mandatory/依赖与真实证据优先；两级确认 | 防止现场认知负担与错误删减；覆盖与 cursor 独立。 |
| D07 | 基线不用声纹/embedding/LLM，模型预训练；阈值为初始默认设计 | B 增强独立；阈值调参仅开发集，验收变更需用户批准。 |
| D08 | 12段语料建议、coverage/ASR 延迟等额外指标 | V3 6–10段建议升级为开发/调参/留出完整划分；未实际测量；无可用真实语料则 BLOCKED。 |
| D09 | 默认主持电脑单麦；手机显示/控制；LAN HTTP 仅可信演示，采音 localhost/HTTPS | 避免移动端安全上下文卡脖子；远程多麦后置。 |
| D10 | 43 原编号不变，子项细分；所有任务初始 TODO | 保留分工与追踪，改依赖和优先级以符合 M0–M6；不含工时。 |
| D11 | 未授权不使用付费/云服务；公开发布另确认 | Token 额度/平台权限未验证，保护录音与声纹。 |

## 原方案核对（已直接读取原文件）
来源：`Rehearsal_PRD_V3.pdf`（14页）、`Rehearsal_团队分工与开发执行方案.pdf`（5页）、`Rehearsal_TODO.md`（43任务及 G1–G6），以及用户提供的本轮修改需求。旧文档为历史参考；新版自包含，不要求 Agent 阅读旧 PDF。已按原 V3 各部分映射：
| V3 页 | 新位置 |
|---|---|
| 1–2 定位/范围/四人场景 | product/README、MVP；原 P0 分级保留全部功能 |
| 3 多端设计 | UX_SPEC、product/prototype；基础与专业界面拆分 |
| 4 计划与审核 | BUSINESS_LOGIC 01/09、CONTRACTS、A07/A08 及 M5 子项 |
| 5 音频/发言人 | BUSINESS_LOGIC 02–04、A09/A11/B02/B04 |
| 6 对齐/覆盖 | BUSINESS_LOGIC 05–06、A10/B03/B05 |
| 7 ETA | BUSINESS_LOGIC 07、A12、eta_cases |
| 8 压缩/调度 | BUSINESS_LOGIC 08–09、A08/A13/A14；主持+成员确认 |
| 9–10 架构/契约/插件 | ARCHITECTURE、CONTRACTS、schema、A02/A03/A19 |
| 11–12 十一支线 | EXTENSIONS、product PRD、B08/B09/C05–C12 子项 |
| 13 测试/验证 | TESTING、真实报告模板、B06、A21 |
| 14 路演/交付 | product/demo、DEPLOYMENT、G1–G6 |
原分工 A/B/C 和两人切换见 TEAM。原 A01–A21/B01–B09/C01–C13 编号全部保留，P0 重分阶段；C10–C12 复合支线拆独立子项。原 UI 示意重新用低保真 Markdown/Mermaid 表达，未生成实际 UI。原 PDF 不必放 repo（避免重复权威来源）。

## 后续 ADR 模板
`ID / date / owner / task / status(proposed/accepted/rejected) / context / options / decision / evidence / consequences / rollback / approval (if needed)`。版本、阈值、provider、部署、模型许可/价格、接口变更都应记录。普通非核心视觉决定可不逐条 ADR；不得把建议写成已测试结果。

### D12 · Windows 开发环境与隔离范围（A01/A02，已采用）

实测 Python 3.13.2、Node 24.14.0、npm 11.9.0，保留 FastAPI、SQLite、React/Vite 原选型。脚本从显式仓库根读取配置并解析 src 命名空间；Linux CI 目标 Python 3.11 / Node 22。默认沙箱禁出站以及回环套接字，带审批运行安装与浏览器/服务集成测试。Git 仅在项目内初始化；子 Agent 使用不相交路径，避免外部 worktree。原始工程 zip 保留在项目内并由 Git 忽略。

### D13 · 本地 ASR 上游预检（A09，待加载验证）

Sherpa-ONNX 引擎与默认中英流式 Zipformer 权重分别标注 Apache-2.0。权重固定 HF 提交 98590b7ed6443e77b714204da2757d75e1a642f4；后续须校验下载、中文 Windows 目录实际加载、推理和延迟。无云音频/真实个人语料处理授权。 [上游权重](https://huggingface.co/csukuangfj/sherpa-onnx-streaming-zipformer-bilingual-zh-en-2023-02-20) · [引擎许可](https://github.com/k2-fsa/sherpa-onnx/blob/master/LICENSE)

### D14 · 基础语音和本地浏览器验证（A09/A19，已实现）

本机 Sherpa-ONNX 2.0.3 使用固定 Hash 的中英 Zipformer。由浏览器原生 Web Audio 重采样至 16 kHz，AudioWorklet 使用 100 ms PCM 包，服务器用独立有界队列与角色权限处理。无模型或识别失败保留手动闭环。B/C 模块独立交付，基础路径依赖为零。

### D15 · 公开录音和现场证据（A21，待实机）

公开许可的 AISHELL-1 与 LibriSpeech 输入用于离线识别和虚拟麦克风技术验证。许可证、样本数、误差分母与测试方法见 [A 主线验证](A_VERIFICATION.md)。输出保留去内容的统计，原始录音与标注留在 Git 忽略的本地目录。物理设备、真实排练及 G2/G4/G5 门槛维持原定标准。

### D16 · 主持快速试讲（A15.2，2026-12-08）

主持点击「开始试讲」即确认原样使用粘贴的完整稿。服务器以单人、300 秒预算准备版本，沿用审批元数据和冻结版本校验，再由 Session Core 开场。一条事务保存项目、版本、会话和开场事件。同一请求编号和讲稿重试时返回原会话。快速入口默认计时，麦克风授权单独操作，原音保存默认关闭。

新增主持专用 `POST /api/v1/sessions/quick`，请求字段为 `script` 和客户端生成的 `request_id`，返回现有 `SessionSnapshot`。v1.0.0 schema 与共享类型保留原版。标准项目工作台入口为 `/projects`。

Windows 全量回归通过 79 项。新增用例覆盖原稿保留、重复请求、事务回滚和无麦克风时的试讲复盘。使用 Chromium 虚拟麦克风和本地 Sherpa-ONNX 验证收音状态切换，输入为合成 PCM。

### 2026-12-12 · A16.3 四人示例与现场提示

- 快速试讲只填空稿。团队示例独立创建项目，预算为 150、150、180、120 秒，正文是虚构片段。所有稿件均须原流程审核，C 的演示依赖 B 的签到规则。
- 手动提案沿用 MANUAL_BUDGET，只开放尚未开始且已审核的候选稿。由服务器复核当前段、依赖、最低预算与确认人，拒绝和过期不切换。预算差与预计节约分别展示。
- 成员视图不含必讲和依赖元数据。仅当块 ID、文本、论点和顺序匹配且过渡语不变时摘要删减，其他情况回退原文。主持按计划核对必讲与依赖。确认进度使用服务器人数，不反推匿名 actor 身份。
- 低置信度不显示精确团队完场值。保留调度器的失败原因和最短需时，搜索超时不作无解结论。快速试讲只有一个整稿块，最近定稿与临时识别分开，不能据此猜测句级光标。复盘待核对项不直接判漏讲。

### 2026-12-12 · A15.5 正式首页与单文件共用互动演示

- 未登录页和快速试讲均提供同一个演示按钮。弹层保留未提交的草稿，独立路由 `/demo` 在凭据和启动票据逻辑之前处理。离线交付物 `product/interactive/Rehearsal.html` 由同一播放器构建，内联依赖和海报。
- 60 秒演示时间轴对应四页科普讲稿和一次调时决定。忘词或脱稿时冻结模拟光标，语速变化同时调整字幕、旁白和本页剩余时长估计。演示进度与 10 分钟预算分开计算，临时干预只影响演示播放，调时决定可切换复盘结局。
- 仅使用浏览器声明为本机服务的中文合成音色。不可用时保留同步字幕。播放器不请求麦克风，不访问真实会话或身份信息。停顿、转录、识别不确定、团队确认和复盘均为模拟，不反馈给 Session Core，不计入 A21。

### 2026-12-12 · A15.6 多角色联动模拟

- 更新 A15.5 的演示计时决定。节选位置、整段排练用时分开显示。停顿、语速、加词、跳过和补讲都进入模拟用时，拖动按已发生输入重新计算，回到决策点另起分支。用户手动接管后不再自动投票，恢复导览可以重新启用后续导览动作。
- 四人示例只枚举三个已审核备选段，跳过锁定句作为发言偏差单独记录。覆盖取自模拟定稿证据。幕后只读，公开内容组件只接收公开页索引，演示外框负责视角切换与故障注入。全部使用浏览器内存，不接真实认证、会话、音频输入或远程语音。
