# Architecture — 默认实施决策

## 选型（默认，不是已验证环境）
| 层 | 默认 | 理由/替换触发 |
|---|---|---|
| Web | React 19 + TypeScript + Vite，npm，CSS tokens；原生 fetch/WebSocket | 多角色共用一套组件；无 Unity/移动原生依赖。A01 实测 Node 22 兼容并锁定版本；若既有工程采用 React 18 可记录兼容性后保留。 |
| API | Python 3.11、FastAPI、Pydantic v2、Uvicorn 单 worker | Python ASR/算法直接集成；避免 Node-Python 服务间网络。若本地 sherpa wheel 不支持平台，先启用独立 worker/容器，不重写后端。 |
| DB | sqlite3 + WAL、foreign_keys=ON、事务与迁移脚本 | 单机单实例适用；只有多实例写入/锁竞争经测试不可接受才迁移 PostgreSQL（需批准部署成本）。 |
| 实时 | WebSocket JSON 控制；独立音频 WS 二进制 PCM；HTTP 资源/快照 | 简单、可审计。无需 Redis/Kafka、WebRTC，后者仅 Media Sync/Hybrid 有需要时评估。 |
| ASR | sherpa-onnx Streaming Zipformer bilingual zh-en 2023-02-20（优先 int8 CPU） | 官方模型有中英在线识别；实际模型许可、下载校验、推理速度、识别指标 A09 实测。若 RTF>1 或无法安装，评估小模型或本地 faster-whisper 分块（注明延迟/非真正流式）；云 ASR 必须授权及明确价格/隐私，不能偷换 mock。 |
| VAD | 音频 RMS 门限 + ASR endpoint，独立活动时长统计 | M2 足够建立可测基线；噪声导致失败再换 Silero 等预训练 VAD，核验许可。 |
| 基础匹配 | Unicode 归一化、token 编辑距离与 n-gram、局部+全局窗口 | 不需要 embedding 也可真实跟稿。B03 默认尝试 sentence-transformers 多语 MiniLM（paraphrase-multilingual-MiniLM-L12-v2），许可/性能验证后锁定。 |
| 声纹 | B02 预训练 sherpa-onnx speaker embedding 或 ECAPA | 可选；只用自愿注册，unknown 拒识，不训练；若效果不达标关闭。 |
| LLM | 默认 none，授权后 OpenAI-compatible HTTP JSON 文本适配器 | 可选结构化/压缩/Q&A；schema 校验、最多一次修复重试、超时回落人工。默认不向云传音频。选择实际 provider/模型、单价、预算需用户确认，不假定 ChatGPT 订阅或比赛 token 能用于 API。 |
| 调度 | Python 有界枚举 + branch-and-bound；候选组合太多则限时合法 best-so-far | 首先简单可解释，规模压力实测后考虑 OR-Tools CP-SAT；超时无解返回 UNKNOWN 而非宣称无解。 |
| 文件 | M5 PDF.js 渲染、pypdf 抽文本；PPTX python-pptx 抽页/备注；用户可手动导出 PDF | 先保留页码/内容，非必要不在服务器运行 Office；动画不承诺，PPT Bridge 后置。 |

版本选择不要求最新；A01 使用 lockfile/requirements 精确锁定通过测试的依赖，记录 OS/Node/Python/模型校验值。没有安装成功或真实速度证据不声称兼容。

## 架构与数据流
```mermaid
flowchart TB
 Host[主持电脑: 麦克风/编辑/控制] -->|HTTP / WS| API[FastAPI 路由与权限]
 Members[成员/观众/投影浏览器] <-->|投影化事件/命令| API
 API --> Core[Session Core: 单写入锁/Reducer]
 Core <--> DB[(SQLite: plan/session/event/snapshot)]
 Host -->|独立 PCM WS| Audio[Audio Adapter / bounded queue]
 Audio --> ASR[本地 ASR worker]
 ASR --> Align[Alignment / Identity / Coverage observations]
 Align --> Core
 Core --> ETA[ETA / Scheduler: 只读快照]
 ETA -->|Proposal| Core
 Core -->|角色投影| API
 Core --> Replay[Replay/Export: 只读事件]
 Compiler[Script Compiler / 可选 LLM] -->|草案| API
 Core --> Ext[可选静态模块/适配器]
 Ext -->|建议/命令| API
```
```mermaid
flowchart LR
 C[contracts] --> Core[session-core]
 C --> Compiler[script-compiler]
 C --> Scheduler[scheduler]
 C --> Providers[providers]
 C --> UI[web]
 C --> Plugins[plugins]
 Core --> Server[server orchestration]
 Compiler --> Server
 Scheduler --> Server
 Providers --> Server
 Plugins --> Server
 Server --> UI
```
依赖图箭头表示“提供契约/结果给”。核心不 import B/C、第三方模型或 UI。服务端是 composition root；A 按静态配置注册实现。增强 UI 作为独立路由或 slot，基础路由始终保留。实时音频、Embedding、LLM 采用有界队列/线程或进程执行，禁止阻塞 asyncio 事件循环。每个 session 的结构命令、观察和提交串行；慢任务基于版本快照，回调过期丢弃。

## 权限与所有权
| 模块 | 可读 | 可写 |
|---|---|---|
| Compiler | 草案、用户授权材料 | 草案/新 revision，通过审核 API；不写运行会话 |
| ASR/Identity/Alignment | 授权音频、plan、只读 cursor/context | Observation；不能直接写状态 |
| ETA/Scheduler | snapshot、覆盖、语速/预算 | 预测/Proposal；不能自行接受 |
| Session Core | 已验证命令和观察、plan、权威日志 | 唯一会话状态写者；事务写入 |
| Replay | 角色允许的事件与媒体索引 | 自身报告，不能改变历史 |
| B/C/Extension | 最小权限角色快照/事件/fixtures | 自己命名空间的输出，经 Core 命令校验 |
| Web | 角色投影、缓存 | 本地视图/命令；不直接数据库 |

## 扩展与资源上限
固定接口、feature flags 与默认实现；不要求 runtime plugin manifest 动态装载。预留 `ProviderMeta {id, version, contract_version, enabled}`，静态代码注册即可。音频队列最多 2s，HTTP 单文件 30MB，默认 4 个并发会话（真实采音单 host/session）；未验证大规模性能。事件日志仅保留 final/结构变化/低频预测，partial 可瞬时广播但不持久化。MVP 单进程；多实例、异步 worker 扩容、对象存储是后续，不是开工条件。

## 参考（核实接口存在，不代表性能或许可证已核验）
- sherpa-onnx 在线中英模型：https://k2-fsa.github.io/sherpa/onnx/pretrained_models/online-transducer/zipformer-transducer-models.html
- 浏览器麦克风安全上下文：https://developer.mozilla.org/en-US/docs/Web/API/MediaDevices/getUserMedia
- AudioWorklet：https://developer.mozilla.org/en-US/docs/Web/API/AudioWorklet
- Uvicorn 部署：https://uvicorn.dev/deployment/

## 目标目录树（随任务创建；当前非所有代码均存在）
```text
Rehearsal/
├── README.md                 # 比赛入口
├── AGENTS.md                 # Agent 执行规范
├── TODO.md / PROGRESS.md
├── .gitignore / .env.example
├── src/
│   ├── README.md             # 比赛技术说明
│   ├── apps/{web,server}/
│   ├── packages/{contracts,session-core,script-compiler,scheduler,providers}/
│   ├── plugins/{perception,experience}/
│   ├── tests/{fixtures,unit,integration,e2e}/
│   └── scripts/
├── product/
│   ├── README.md             # 比赛正式 PRD
│   ├── user-flow.md / demo.md
│   ├── prototype/ / ui/
└── docs/                     # MVP、逻辑、契约、UX、测试、团队、安全、扩展、决策
```
依赖锁文件、配置与源码随 A01 等任务生成；空目录不要求提交。
