# PROGRESS — 交接记录

当前状态为 A 主线代码接通，本机回归与公开中英录音验证通过。M0 已验收，M1 的物理多端门槛和 M4 实机量化门槛待测。B/C 由真人队友独立负责。就绪工作以 TODO 为准。

## 接力模板（追加，不覆盖历史）
| 时间 UTC | Agent/Owner | Task ID | 状态前→后 | 分支/commit | 变更路径 | 命令及退出码 | 证据/真实或模拟 | 阻塞/回退/下一步 |
|---|---|---|---|---|---|---|---|---|
| 2026-12-07 | 文档编制 | DOC-INIT | — | — | 工程规范、schema、fixtures | 见 `docs/BUNDLE_CHECK.md` | 文档验证，不是应用测试 | 先执行 A01 |

阻塞项另记：任务 / 根因 / 已尝试 / 受影响任务 / 不受影响任务 / 恢复条件 / 人工授权需求。不要记录密钥或个人数据。

## 2026-12-07 · A01 领取

已在项目目录解包并初始化 main。工程包校验通过（52 个定义、56 个任务）。A01 进入开发。感知子 Agent 正在只读预检 A09；未领取或提前实现未就绪任务。

## 2026-12-07 · A01 / A02 验收，启动 A03 / A07

- A01 DONE。Windows 11 x64、Python 3.13.2、Node 24.14.0、npm 11.9.0。隔离虚拟环境和 npm 锁文件完成；pip check、前端生产构建、FastAPI health/入口、Playwright Chromium 回环烟测均退出 0。常规沙箱阻塞注册表及 Windows asyncio 回环 socketpair，审批后本机测试成功。CI 配置以 Python 3.11 / Node 22 为基线，待 CI 实际运行。
- A02 DONE。保留 1.0.0 schema，新增 Pydantic 适配及由 schema 生成的 TS 声明。Python→Node→Python 样例、负样例、错误码、类型生成一致性和文档包均通过。A01/A02 联合套件为 8 passed；无真实语音或多人设备证据。
- A03 由 A 实现权威内核。A07 分配给 /root/experience，在计划编译器与对应单测路径独立开发。/root/perception 已完成 A09 只读预检，代码与数据均未更改；权重来源、许可及 Windows 路径风险已记录。
- 目前只有服务端和浏览器入口，随后集成会话状态、持久化与工作台。

## 2026-12-07 · 会话核心、存储和计划编译

- A03/A04 DONE。权威事件 reducer、可注入计时、SQLite WAL、幂等命令和启动恢复通过回归。故障注入触发事务撤销，DB 中无伪成功或部分提交。重启动作回到最后已写检查点并追加 gap。
- A07 DONE。/root/experience 交付编译器与 22 项单测；A 审查、接入计划 API，并验证认证、显式审批、冻结、复用及修订不可变。A03/A04/A07/计划 API 合计 28 passed，校验脚本退出 0。
- A15 UI 交给 /root/experience，A 开发根路由、主持闭环和真人浏览器端验收。/root/perception 正并行准备 B01 的评估工具，尚无同意语料，M4 不依赖增强模块。

## 2026-12-07 · A02 共享基线与队友交接

- A02 冻结提交 95c65327a24df173d6b7f792b2fa611e0ad8ebf7，wire v1.0.0。schema SHA-256 833b7c84941866608cfd1c7956f90f50ee1c65493b7702414dbc8c2e4c23071e，与用户提供的 A 集成说明完全一致。交接 ZIP 位于 `data/handoff/Rehearsal-A02-v1.0.0-95c6532.zip`，直接从基准提交归档，校验通过。
- 按用户更新，B/C 由真人独立开发，A 不领取 B/C。此前 B01 草稿经本机合成测试，已移至忽略目录 `data/agent-handoff/b01/`；主线无该源码或依赖，B01 恢复 TODO。收到模块与 HANDOFF 后由 A 在本地集成分支审查、接线、跑回归与关闭增强回退。
- 两个真实子 Agent 的后续运行因账号使用限额退出。A 接续工作台 UI 和 ASR 接线；从此仅委派 A 所有的任务。感知 Agent 下载 ASR 权重并验证引擎；中英 Windows OS 合成 PCM 的推理报告为 SIMULATION，不作为实机人声证据。

## 2026-12-07 · A 主线应用与对照验证

- M0 的计划工作台、审核冻结、浏览器主持和数据库恢复已通过。A05/A14.1/A17 的浏览器多角色、十秒掉线恢复、两端确认、公开投影隔离通过，A16.1 的两台物理设备实测尚需安排。
- 基本 M2–M4 代码已接通真实本地 PCM/ASR、跟稿定位/覆盖、发言人交接、手动接管、动态语速/ETA、告警、合法压缩/多人确认、事件复盘及脱敏导出。A08/A13 的受保护分支和 20 条求解向量通过。A19 的关闭增强/无模型时手动闭环保持可运行。A20 的同意、角色隔离和媒体删除用例通过。
- 公开录音测试采用 AISHELL-1 与 LibriSpeech test.clean，中文 10 段 CER 6/126（4.76%），英文 20 段 WER 40/441（9.07%），30/30 有 final。浏览器虚拟麦克风两次运行各得到 4 个 final（中英各 2）、0 音频缺口和 0 保存的原音，自动覆盖分别为 2 与 1 次。Windows 测试服务器由子进程改为可显式关闭的本地 Uvicorn 线程，已复测清理。详见 [A 主线核验](docs/A_VERIFICATION.md)。
- A09/A10/A11/A12/A14/A16.1/A16.2/A18/A21 的剩余验收需要实际麦克风、同意的团队分工讲稿和参与者、至少两台物理设备与四终端十分钟记录。真实交接、受影响成员现场接受自动压缩及独立留出时延/准确率/预测误差仍待测。本轮用户安排先进行自动化和公开录音验证。M4 完整验收和依赖 A21 的 M5/M6 集成等待现场证据。
- B/C 职责由真人队友保留；未接入增强和外部 API。下一批为实际设备、真实团队样本与留出评估，之后才推进可选增强。

- A08/A13/A19 的各自软件测试通过，依赖任务的现场验收尚未通过，任务状态保留 BLOCKED。

- 最终回归为 76 passed，生产构建、工程包校验和 Node 22.23.5 类型检查均退出 0。最终公开录音浏览器复测退出 0，2 个中文和 2 个英文 final，1 次自动论点覆盖，0 音频缺口和 0 原音落盘。公开录音离线结果与浏览器报告保留在 `data/reports/`，统计见 A 主线验证。

## 2026-12-07 · Windows 工作台启动入口

- 根目录新增 `START.bat` 和 `STOP.bat`，README 首节记录登录、创建讲稿、开始排练、复盘和改用其他端口的步骤。沿用 FastAPI 提供 Vite 生产构建与 API 的单端口结构。Windows 11、Python 3.13.2、Node 24.14.0、npm 11.9.0 上验证。
- 实际运行 `START.bat`，8000 已有监听并返回另一服务的健康响应，脚本提示改用 8010（退出 1）。`START.bat 8010` 成功（退出 0），重复启动复用原实例。`STOP.bat` 和重复停止均退出 0，确认只关闭 8010，8000 的监听进程及健康响应保持正常。重新启动后正式入口 `http://127.0.0.1:8010/` 使用默认数据目录运行，日志在 `data/windows-launcher/server.log`。
- 有界面 Edge 通过正式入口用独立的本机 SQLite 数据执行主持登录、创建项目、审核及冻结讲稿、开始／暂停／继续／结束排练、查看复盘和下载脱敏 JSON（退出 0）。确认会话来源为 `REAL`、真实写入 SQLite，未启用麦克风，未使用 fixtures。测试库位于 `data/windows-launcher/product-smoke/`。
- 前端生产构建和 `pip check` 退出 0。无界面 Edge 首轮回归为 75 通过、1 个预算界面用例超时。随后以 `python -m pytest src/tests --headed --browser-channel msedge -q` 复跑，76 项全部通过（退出 0）。本轮范围为启动和手动排练，现场语音验收状态沿用 A21 记录。

## 2026-12-08 · A15.2 快速试讲

- A 领取 P0 快速试讲。主持首页提供单段原稿入口，后端复用版本校验、Session Core 和复盘。
- A15.2 DONE。Windows 上 `npm --prefix src/apps/web run build`、`python -m pytest src/tests -q`（79 passed）均退出 0。新增回归验证粘贴原稿后一次点击开场、默认 300 秒、跨请求幂等、失败事务回滚、无麦克风时持续计时并打开本次复盘。现有项目工作台流程一并通过回归。
- Chromium 虚拟麦克风使用本地合成 PCM 驱动真实 Sherpa-ONNX，观察到「当前仅计时」→「已在听」→「当前仅计时」，出现实际转录，并完成无原音落盘的复盘。证据位于 `data/reports/quick-rehearsal-mic.json`。
- 已检查 8010 的项目实例无进行中或暂停的会话，按原启动脚本重载。现有本机入口返回健康响应，OpenAPI 已列出快速试讲接口。

## 2026-12-08 · 快速试讲公开录音复测

- 复用原先 AISHELL-1 与 LibriSpeech 的 4 段公开录音，在本机 8010 经快速试讲入口及 Chromium 虚拟麦克风完成回放，验收脚本退出 0。开麦时两种语言均实际显示在现场转录区。4 条最终转录全部在同一次复盘的语音列表逐条核对，中文 2 条、英文 2 条。音频缺口 0 次，原音落盘 0 份。
- 复测材料位于 `data/public-asr/quick-rehearsal-bilingual.wav`（39.049 秒）和同目录 `quick-rehearsal-script.txt`，详情见 `data/reports/quick-rehearsal-public-audio.json` 及 [A 主线验证](docs/A_VERIFICATION.md)。物理麦克风与现场验收独立保留待测状态。

## 2026-12-08 · A15.3 快速试讲音频文件测试

- A 领取 A15.3，使用户可在浏览器里选择授权录音，直接走本地模型和复盘。
- 快速试讲接受 WAV 和 MP3（50 MB、10 分钟以内）。浏览器解码后按原速通过现有 PCM 通道送本地模型，复盘标记「测试音频文件」，服务不保存这类输入的原音。沿用现有主持权限与音频同意。
- Windows 本地 Edge 实测退出 0。39.049 秒公开 WAV 在现场显示中英文，复盘中文、英文各 2 条定稿，麦克风请求、音频缺口、原音保存均为 0。将另一段公开样本编码为 MP3 后也走通复盘。报告位于 `data/reports/quick-audio-file-check.json`，WAV 复盘截图位于 `data/reports/quick-audio-file-replay.png`。这两次使用真实识别引擎和录音文件，物理麦克风和多人现场验收仍待完成。
- `npm --prefix src/apps/web run build` 和 `python src/scripts/validate_bundle.py` 均退出 0。快速试讲浏览器回归覆盖损坏文件重试、无需麦克风和短于一个 PCM 包的文件定稿。该回归用测试识别适配器断言实际 PCM 和复盘链路。
- A15.3 DONE。独立运行 `python -m pytest src/tests/e2e/test_a15_2.py --browser-channel msedge -q`，2 项通过，退出 0。全量 `python -m pytest src/tests --browser-channel msedge -q` 在有界面和无界面 Edge 上均为 79 项通过、A16.2 多人预算输入 1 项超时，退出 1。在 `6950f55` 的独立前端构建上复现该用例同一超时。

## 2026-12-12 · GitHub 首发核验

- 发布基准为整合 B 模块后的 1a85517。包含 Windows 启动入口和 A15.3 的本地交付。根据 [B 交接记录](HANDOFF.md) 同步 B01–B07 的 BLOCKED 快照，保留真实语料、模型及集成验收条件。
- Windows、Python 3.13.2、Node 24.14.0、Chromium。npm ci、前端生产构建、工程包校验和 Issue 导入器模拟回归退出 0。全量首次运行 118 项通过，A16.2 因 Windows 默认编码误读 UTF-8 中的测试成员名而超时。测试辅助函数显式读取 UTF-8 后，A16.2 单独复跑通过，python -m pytest src/tests -q 全量复跑 119 项通过，退出 0。
- 本轮证据覆盖自动化测试和本地浏览器回环。真实团队现场、物理麦克风与 M4 量化门槛沿用 A21 的待验状态。原始音频、权重和本机配置留在测试环境。

## 2026-12-12 · A15.4 离线路演与快速试讲素材

- A 领取 A15.4。原有演示流程需要启动服务、准备分工、登录和多端配合。新增离线模拟材料与单人试用样稿，保留真实演示流程和 A21 阻塞状态。
- 基线 1a85517。/root/proof 只读核对确认规则，/root/sample 和 /root/cover 分别在 data/ 下独立准备合成音频与封面插画。A 负责演示、测试和集成。

## 2026-12-12 · A 审查 C 体验包并接入主仓

- 接收 C01–C04、C13 交付，A 先复核 C01 和 A02 契约。主仓基线 1a85517，原有未提交工作与并行 A15.4 保留。按命名空间移植，主应用走默认关闭的独立开关，不替换基础路由。

- C01 DONE。A 复核 ZIP 共享 JSON 与主仓一致，保留主仓构建与锁文件。独立预览 3 项通过，主应用构建与 validate_bundle 退出 0。继续验收 C02/C03，A 集成协作者 /root/review_views 和 /root/review_replay 分别处理控制台和离线复盘模块，工作路径分离。

## 2026-12-12 · A15.5 自助演示

- A 领取正式首页内置演示。两类入口共用本地模拟播放器，使用有授权说明的网上素材和中文讲稿。与独立文件 A15.4 和 A21 真实验收分开。
- 按用户新要求加入时间轴拖动、跟随式字幕、本机中文合成语音、忘词、快慢、脱稿干预和恢复。首版三项 Edge 测试通过后继续扩展验收。
- DONE。Windows / Python 3.13.2 / Node 24.14.0 / Edge。先复现登录页没有演示入口和播放器缺少滑块，新增断网复制测试再发现拖动后偶发停播。显式处理松手、取消和失焦后复测通过。首次试播发现旁白被截断，调整语速后默认流程 15 句均收到本机合成结束事件。独立文件为 `product/interactive/Rehearsal.html`。
- `node src/apps/web/standalone/export-demo.mjs`、`npm.cmd --prefix src/apps/web run build` 和 `python src/scripts/validate_bundle.py` 退出 0。运行 `python -m pytest src/tests/e2e/test_a15_5.py src/tests/e2e/test_s1_windows_start.py src/tests/e2e/test_startup.py src/tests/e2e/test_a15_2.py src/tests/e2e/test_a15_4.py src/tests/e2e/test_a16_3.py src/tests/integration/test_s1_launch_auth.py -q --browser-channel msedge`，20 项通过，退出 0。截图、音色事件和报告在 `data/reports/entry-demo-1212/` 下的 `mobile.png`、`derail.png`、`narration.json`、`regression.xml`。全部为本机模拟，未采音或触发真实成员会话，A21 独立验收。

## 2026-12-12 · A16.3 终场冲刺

- A 领取。基线 1a85517，保留并行 A15.4、A15.5、C 集成与启动器工作，仅增量接线。A21 仍缺真实多人现场证据。

## 2026-12-12 · A16.3 验收

- BLOCKED。Windows / Node 24.14.0 / Python 3.13.2 / Edge。先验证填入示例、开场检查、手动选精简稿、复盘建议缺失，逐项实现。首次 Edge 沙箱启动失败，改用获准的本机无头浏览器。独立副本初次遗漏预览 fixtures 导致类型检查失败，最终按完整 src 清单离线安装并构建通过。
- 领取时遗漏依赖状态核对，误标 DONE 后 validate_bundle 退出 1。next_task 确认 A16.2、A18 尚为 BLOCKED，已撤销完成标记，保留全部依赖。现有功能仅作本机预演，必要时回退手动录入和确认。上游验收完成后重跑 A16.3 和任务图校验方可结项。
- npm.cmd --prefix src/apps/web run build、python -m pytest src/tests/unit src/tests/integration -q（134 通过）、python -m pytest src/tests/e2e --browser-channel msedge -q（32 通过）、python src/scripts/validate_bundle.py、git diff --check 均退出 0。并行首页海报迁移后，独立副本路演、A16.3、投影 12 项通过。详见 [测试范围、复现和截图](docs/a16-3/README.md)。
- 仅测试本机服务器、浏览器与合成样例。A21 真实多人设备、语音、现场量化仍 BLOCKED。启动器、路演及增强模块仍与其他窗口共享未提交文件，本轮未混合提交或推送。

## 2026-12-12 · A15.6 多角色模拟

- A 接手展示范围，确认 A15.5 DONE，基线 1a85517，保留其他集成与所有 BLOCKED。先补行为测试，再从演示状态还原视图。

- A15.6 DONE。旧版缺「我来处理」，新用例先失败。原回归发现拒绝后花园举例未在首屏展开，补回后原测试全部通过。保留图书馆材料、A15.5 测试及其他窗口改动。
- 2026-12-12 Windows、Edge、Python 3.13.2、Node 24.14.0。npm.cmd --prefix src/apps/web run build、node src/apps/web/standalone/export-demo.mjs、相关回归 28 项（含新增 8 项）、python src/scripts/validate_bundle.py、git diff --check 均退出 0。见 [命令、分支对照和八张截图](docs/a15-6/README.md)，本机报告 data/reports/a15-6-results.xml。
- [单文件](product/interactive/Rehearsal.html) 复制到临时空目录后通过断网导览、拒绝和全屏公开页检查。后台为只读概念，时间和证据全为模拟，未改真实角色、A21 或任何 BLOCKED 任务。未提交、未推送。

## 2026-12-12 · 首次使用与路演需求移交

- 本机 1a85517 加未提交工作区。复核两版离线模拟、PPT 文本、首页和四人流程。将 [执行单](docs/UX_DELIVERY.md) 交给「Rehearsal 最终冲刺实施与演示验收」会话，由 A 串行领取。新增 A15.7、A15.8、A16.4、A15.9、A18.1。未领取实现任务，未修改业务代码、原有依赖或验收门槛。
- Windows / 仓库 .venv。python src/scripts/validate_bundle.py、python src/scripts/next_task.py --owner A --max-stage M5、git diff --check 均退出 0。共 67 项，43 个原编号保留。首批可领取 A15.7、A16.4。A15.9 需另核 A15.4 接手状态，A18.1 等待 A18。这里只验证文档和任务图，未验收新增软件功能或现场实测。

- 2026-12-12 · A · A15.7 IN_PROGRESS · 基线 1a85517 加工作区。

- 2026-12-12 · A · A15.7 DONE · 基线 1a85517 加工作区。
- Windows / Edge。旧版看 60 秒演示按钮缺失。新首页、站内及离线主线完成。构建、导出、任务单 Edge 18 项（含原星际行为）、validate_bundle、git diff --check 均退出 0。[截图及命令](docs/a15-7/README.md)。无真人试用或实测，回退保留 90 秒逐页版。

- 2026-12-12 · A · A15.8 IN_PROGRESS · 基线 1a85517 加工作区。

- 2026-12-12 · A · A15.8 DONE · 基线 1a85517 加工作区。
- Windows Edge。原入口找不到四人样稿。构建、任务单 11 测试、文档校验和差异检查退出 0。[三次点击、七次核稿及恢复证据](docs/a15-8/README.md)。

- 2026-12-12 · A · A16.4 IN_PROGRESS · 基线 1a85517 加工作区。

- 2026-12-12 · A · A16.4 DONE · 基线 1a85517 加工作区。
- Windows Edge。构建、10 个任务单测试、文档与差异检查退出 0。[首屏与双窗口](docs/a16-4/README.md)。未解除 A16.3。

- 2026-12-12 · A · A15.4 IN_PROGRESS 接手。原执行会话已中断且未加载，依赖 A15.3 DONE。保留原成果复验。

- 2026-12-12 · A · A15.4 DONE · 基线 1a85517 加工作区。
- Windows Edge，python -m pytest src/tests/e2e/test_a15_4.py -q --browser-channel msedge 两项通过，validate_bundle.py 与 PowerPoint 16.0 只读 check.ps1 -Tag preUX 均退出 0。逐页核对 7 张图与备注，原 PPT SHA256 66e3421dfc6e368ade62d73a0c3af90e5b77fdcf06baf6910aa798812163a93a。单文件断网模拟、确认与拒绝、样稿可用。回退手动翻页。

- 2026-12-12 · A · A15.9 IN_PROGRESS · 基线 1a85517 加工作区。

- 2026-12-12 · A · A15.9 DONE · 基线 1a85517 加工作区。
- 原试讲稿缺必讲句和试点结论，已对齐两版模拟与七页 PPT。Windows 构建、Edge 7 项、PowerPoint 逐页预览、包校验与 git diff --check 退出 0。[证据、来源与限制](docs/a15-9/README.md)。本地样音受忽略规则影响，离线 HTML 不依赖它。A18.1 经 next_task 确认依赖 A18=BLOCKED，保持 TODO，A21 未验。
2026-12-12 · A · A15.10 IN_PROGRESS · 1a85517 加现有工作区，独立真实协作路演。

2026-12-12 · A · A15.10 DONE · Windows / Python 3.13.2 / Edge。原构建缺现场路演入口，新增测试退出 1。npm.cmd --prefix src/apps/web run build 退出 0。$env:STAGE_CAPTURE='1'; .venv\Scripts\python.exe -m pytest src/tests/e2e/test_a15_10.py src/tests/e2e/test_a16_4.py src/tests/e2e/test_a15_8.py src/tests/e2e/test_a16.py -q --browser chromium --browser-channel msedge -x --tb=short --disable-warnings 退出 0，7 passed，18 warnings。git diff --check 退出 0。真实本机服务、临时库、虚构示例稿，三独立上下文同意和拒绝、撤回、换人、刷新与复盘，另验同浏览器新窗口无主持身份。[证据](docs/a15-10/README.md)。不含真实音频和跨设备验收，A21 状态不变。保留混合工作区未提交修改。
2026-12-12 · A · A15.11 IN_PROGRESS · 接续现场路演，分开总控视角和实际发言人。

2026-12-12 · A · A15.11 DONE · Windows 及本机 Edge，基线 1a85517 加工作区。先复现换人继承音频授权 test_a15_11.py 退出 1。新增角色栏使 A16.4 首屏确认按钮被挤出，调整待确认布局后回归通过。
- npm.cmd --prefix src/apps/web run build 退出 0。分享文件与 dist/director.html SHA256 一致，2D863160441241FD948BF5D1B8003425C3B4E98762B3DA68A3B629D09B35F2F2。
- .venv\Scripts\python.exe -m pytest src/tests/unit src/tests/integration -q --disable-warnings --tb=short 退出 0，135 passed / 1 warning。
- .venv\Scripts\python.exe -m pytest src/tests/e2e/test_a15_11.py src/tests/e2e/test_a15_10.py src/tests/e2e/test_a16_4.py src/tests/e2e/test_a16.py src/tests/e2e/test_a15_2.py src/tests/e2e/test_a16_3.py --browser chromium --browser-channel msedge -q --disable-warnings --tb=short 退出 0，16 passed / 37 warnings。增加断网条件后单独复跑 A15.11，4 passed / 11 warnings，退出 0。git diff --check 退出 0。
- [使用与证据](docs/a15-11/README.md)。浏览器真实服务测试和分享版模拟分开。本机虚拟麦克风，未实测物理设备、未发布。保持原工作区未提交修改，未标记 A21。

### GitHub 公开包复核 · A15.11

- 前述 SHA256 对应交付时的本地版本。公开分享版补齐 React、React DOM 和 Scheduler 许可后重新构建，`product/director/Rehearsal.html` 与构建输出一致。公开版 SHA256 为 `4AE9E6EBAD0CACD0440D178B8F8D4BDCE25BADCA80E22AF4E7ECB7F9614DE897`。
- 将音频授权单元测试改为 test_a15_11_consent.py，避免与端到端测试重名。麦克风测试使用 Playwright 配置的浏览器通道，默认 Chromium，也支持指定 Edge。合成样音留在本地，使用说明保留对应讲稿。
