# TODO — Agent 可执行开发 Backlog V4.0

所有任务初始 `TODO`；保持 43 个原始 ID，新增细分子项。A-only 默认执行 A 的 M0–M4 主线；M5 及 M6 自愿选择，B/C 不自动分配。M0–M4 P0、M5 P1、M6 P2（V3 推荐 P1 支线 C05–C09 在 M6 仍列 P1 可选）。`DONE` 只能在实际测试与验收通过后标记；`IN_PROGRESS` 领取中；`BLOCKED` 记录根因与恢复条件。[GitHub Issues](https://github.com/Larryppg/Rehearsal/issues) 管理跨成员状态，A 在此同步 Status 快照和复选框。依赖是 Task ID；阶段顺序参见 MVP。B/C 从 A02 fixtures 起可独立开发，M5/M6 阶段标签只约束最终集成，不约束提前独立研发。非核心功能不得阻塞 M4。A01 自身建立测试运行框架，后续任务必须创建所列具体测试文件，不得以命令缺失、skip 或无测试通过。所有任务均可读全仓；可写范围不包含共享核心除非明确列出且 A 审核。各成员在 Issue 和 PR 记录状态和测试结果，A 同步 TODO 和 PROGRESS；同一模块多个任务避免同时修改同一文件。B/C 如需主仓接线，由 A 提交。

## 快速领取顺序

优先按 M0 → M4 阶段内拓扑序，不按数字 ID 强行排序。A01 后 A02；M0 A03→A04，A07 与 A03 可并行，A15→A16；M1 A05→A14.1→A16.1，A17 独立；M2 A20→A09→A10→A11→A12；M3 A08→A13→A14→A16.2；M4 A18/A19→A21。任务 blocked 时执行其余就绪项。A02 后 B/C 独立使用 fixtures。每阶段门槛见 docs/MVP.md。


## A · 主干（独立 MVP）

### [x] A01 · 初始化仓库、环境与 CI
- Task ID: A01
- Owner: A
- Priority: P0
- Stage: M0
- Status: DONE
- Dependencies: NONE
- Objective: 建立可复现的空仓库启动路径。
- 必读文档: AGENTS.md；docs/MVP.md；docs/ARCHITECTURE.md；docs/DEPLOYMENT.md；docs/TESTING.md; product/README.md 对应功能。
- 允许修改的文件: README.md, src/README.md, src/apps/web/, src/apps/server/, src/scripts/run.py, src/tests/, .github/workflows/, .env.example, .gitignore, src/tests/integration/test_a01.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: 建立 React/Vite 与 FastAPI 单实例，锁定依赖，配置 pytest 和浏览器测试 fixture；实现 /health 与基础启动/构建脚本；不下载未知模型。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；A 独立闭环，基础实现先于增强。不扩大至 M5/M6。
- 输入与输出: 空仓库→可运行空应用、health、锁文件。
- 异常处理: 依赖不兼容记录版本并选兼容包，不改默认架构。
- 测试命令: `python -m pytest src/tests/integration/test_a01.py -q`；`python src/scripts/validate_bundle.py`；`npm --prefix src/apps/web run build`（A01 建立；B/C 独立预览用 fixtures 配置）。
- 验收标准: 干净环境 README 命令可启动，health 200，构建和首个非空 smoke 通过，CI 不依赖密钥。
- 失败后的备选方案: 依赖不兼容记录版本并选兼容包，不改默认架构；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: 项目骨架、锁文件、CI、运行说明；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: A02。

### [x] A02 · 冻结共享契约与 fixtures
- Task ID: A02
- Owner: A
- Priority: P0
- Stage: M0
- Status: DONE
- Dependencies: A01
- Objective: 让所有人能独立开发。
- 必读文档: AGENTS.md；docs/MVP.md；docs/CONTRACTS.md；docs/BUSINESS_LOGIC.md；docs/TEAM.md; product/README.md 对应功能。
- 允许修改的文件: src/packages/contracts/, src/tests/fixtures/, src/scripts/validate_bundle.py, docs/CONTRACTS.md, src/tests/unit/test_a02.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: 校验 schema、生成或同步 Pydantic/TS 类型；补非法引用/错误码/角色投影/版本测试；公布冻结 commit。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；A 独立闭环，基础实现先于增强。不扩大至 M5/M6。
- 输入与输出: schema/JSON→两端类型、正负 fixtures。
- 异常处理: 不兼容需 A 审核 ADR，不覆盖旧 fixtures。
- 测试命令: `python -m pytest src/tests/unit/test_a02.py -q`；`python src/scripts/validate_bundle.py`。
- 验收标准: 文档包验证、JSON 正负样例、Python/TS roundtrip 通过；B/C 可在无实时后端下读 fixture。
- 失败后的备选方案: 不兼容需 A 审核 ADR，不覆盖旧 fixtures；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: 版本化契约、类型、fixture、测试；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: A03, A07, A19, B01, B02, B03, C01, C02, C03, C05, C06, C07, C08, C09, C10, C11, C12。

### [x] A03 · Session Core 权威 reducer
- Task ID: A03
- Owner: A
- Priority: P0
- Stage: M0
- Status: DONE
- Dependencies: A02
- Objective: 实现可重放的会话状态机。
- 必读文档: AGENTS.md；docs/MVP.md；docs/CONTRACTS.md；docs/BUSINESS_LOGIC.md; product/README.md 对应功能。
- 允许修改的文件: src/packages/session-core/, src/apps/server/, src/tests/unit/test_a03.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: 实现创建/开始/暂停/恢复/结束/手动选段/成员/coverage，纯 reducer、权限/版本与幂等；时钟注入。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；A 独立闭环，基础实现先于增强。不扩大至 M5/M6。
- 输入与输出: Command+snapshot→events/result/new snapshot。
- 异常处理: 非法状态、冲突、重复返回规范错误；不部分提交。
- 测试命令: `python -m pytest src/tests/unit/test_a03.py -q`；`python src/scripts/validate_bundle.py`。
- 验收标准: 同一日志得到同一状态；暂停时钟、角色、重复命令、回讲不清覆盖用例通过。
- 失败后的备选方案: 非法状态、冲突、重复返回规范错误；不部分提交；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: Core、reducer 测试；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: A04, A16。

### [x] A04 · 存储计划、会话、事件与媒体索引
- Task ID: A04
- Owner: A
- Priority: P0
- Stage: M0
- Status: DONE
- Dependencies: A03
- Objective: 确保重启恢复真实历史。
- 必读文档: AGENTS.md；docs/MVP.md；docs/ARCHITECTURE.md；docs/CONTRACTS.md；docs/FAILURE_POLICY.md; product/README.md 对应功能。
- 允许修改的文件: src/apps/server/, src/packages/session-core/, src/scripts/, src/tests/integration/test_a04.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: SQLite WAL 迁移；事务同时写 event/snapshot/command result；checkpoint 每秒；恢复 RUNNING→PAUSED。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；A 独立闭环，基础实现先于增强。不扩大至 M5/M6。
- 输入与输出: plan/event/clock→DB、replay snapshot。
- 异常处理: 事务失败回滚，恢复标 gap，不重造时间。
- 测试命令: `python -m pytest src/tests/integration/test_a04.py -q`；`python src/scripts/validate_bundle.py`。
- 验收标准: 事务回滚、重启、重复 ID、replay 及持久时钟测试通过。
- 失败后的备选方案: 事务失败回滚，恢复标 gap，不重造时间；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: DB schema/迁移、存储与恢复；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: A05, A15, A18。

### [x] A05 · HTTP/WS 多人房间与重连
- Task ID: A05
- Owner: A
- Priority: P0
- Stage: M1
- Status: DONE
- Dependencies: A04,A15,A16
- Objective: 多端接入且角色隔离。
- 必读文档: AGENTS.md；docs/MVP.md；docs/CONTRACTS.md；docs/ARCHITECTURE.md；docs/FAILURE_POLICY.md; product/README.md 对应功能。
- 允许修改的文件: src/apps/server/, src/apps/web/src/base/, src/packages/session-core/, src/tests/integration/test_a05.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: auth/邀请/加入、控制 WS、snapshot+增量、心跳/重连、按角色过滤和 redacted 序列；复用 HTTP command。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；A 独立闭环，基础实现先于增强。不扩大至 M5/M6。
- 输入与输出: 令牌/command→role view、事件。
- 异常处理: 过期令牌拒绝；丢 seq 重拉；断线只读。
- 测试命令: `python -m pytest src/tests/integration/test_a05.py -q`；`python src/scripts/validate_bundle.py`。
- 验收标准: 两端连接/权限/乱序/断10s恢复/重复命令固定测试通过。
- 失败后的备选方案: 过期令牌拒绝；丢 seq 重拉；断线只读；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: API/WS、角色 DTO 测试；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: A09, A17, A20, A21, A14.1, A16.1。

### [ ] A06 · PPT/PDF 与讲稿导入 （可选）
- Task ID: A06
- Owner: A
- Priority: P1
- Stage: M5
- Status: TODO
- Dependencies: A07,A21
- Objective: 恢复 V3 的文件导入能力。
- 必读文档: AGENTS.md；docs/MVP.md；docs/BUSINESS_LOGIC.md；docs/DEPLOYMENT.md；docs/UX_SPEC.md; product/README.md 对应功能。
- 允许修改的文件: src/packages/script-compiler/, src/apps/server/, src/apps/web/src/base/, src/tests/integration/test_a06.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: PDF 文本与页索引、PPTX 页和备注提取；校验30MB/MIME/zip bomb；文本手录不阻塞；PPTX 无法渲染提示转 PDF。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；A 独立闭环，基础实现先于增强。不得阻塞 M4。
- 输入与输出: 真实 PDF/PPTX→页、文本、来源。
- 异常处理: 解析失败保留草案，手动录入或转 PDF。
- 测试命令: `python -m pytest src/tests/integration/test_a06.py -q`；`python src/scripts/validate_bundle.py`。
- 验收标准: 真实各1份授权文件导入页码一致；恶意/超限拒绝；M4 仍可运行。
- 失败后的备选方案: 解析失败保留草案，手动录入或转 PDF；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: 导入 adapter、样例和测试；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: A07.1, A15.1, A17.1。

### [x] A07 · 手动讲稿编译与审核冻结
- Task ID: A07
- Owner: A
- Priority: P0
- Stage: M0
- Status: DONE
- Dependencies: A02
- Objective: 无 AI Key 的合法计划生成。
- 必读文档: AGENTS.md；docs/MVP.md；docs/BUSINESS_LOGIC.md；docs/CONTRACTS.md; product/README.md 对应功能。
- 允许修改的文件: src/packages/script-compiler/, src/apps/server/, src/tests/unit/test_a07.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: 手录成员/段/claim/依赖/full；单位计数、预算校验、DAG、审核后不可变 revision；预留 variants。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；A 独立闭环，基础实现先于增强。不扩大至 M5/M6。
- 输入与输出: 草稿→PlanRevision 或错误。
- 异常处理: 空稿、循环、缺 mandatory 或预算不合拒绝。
- 测试命令: `python -m pytest src/tests/unit/test_a07.py -q`；`python src/scripts/validate_bundle.py`。
- 验收标准: 合法 fixture 可冻结；无环、引用、预算、旧版不变和审核测试通过。
- 失败后的备选方案: 空稿、循环、缺 mandatory 或预算不合拒绝；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: 编译器、验证器、计划 API；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: A06, A08, A10, A15, A07.1。

### [ ] A07.1 · AI 结构化讲稿候选 （可选）
- Task ID: A07.1
- Owner: A
- Priority: P1
- Stage: M5
- Status: TODO
- Dependencies: A06,A07,A21
- Objective: 恢复 V3 智能编译能力。
- 必读文档: AGENTS.md；docs/MVP.md；docs/BUSINESS_LOGIC.md；docs/ARCHITECTURE.md；docs/DEPLOYMENT.md; product/README.md 对应功能。
- 允许修改的文件: src/packages/script-compiler/, src/packages/providers/, src/apps/server/, src/tests/integration/test_a07_1.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: 授权后文本 LLM 返回 schema 草案，标证据，验证后人工审核；本地规则/手录 fallback。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；A 独立闭环，基础实现先于增强。不得阻塞 M4。
- 输入与输出: 授权讲稿/PPT文本→DraftPlan。
- 异常处理: API 无权/格式错误1次修复后人工。
- 测试命令: `python -m pytest src/tests/integration/test_a07_1.py -q`；`python src/scripts/validate_bundle.py`。
- 验收标准: 真实授权调用或本地真实候选标明来源；非法JSON、引用和人工审核测试；云未授权则阻塞本增强，不影响M4。
- 失败后的备选方案: API 无权/格式错误1次修复后人工；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: LLM adapter、审核样例；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: A08.1, A15.1。

### [ ] A08 · 已审核压缩分支与内容保护
- Task ID: A08
- Owner: A
- Priority: P0
- Stage: M3
- Status: BLOCKED
- Dependencies: A07,A12
- Objective: 可供算法选择的真实压缩稿。
- 必读文档: AGENTS.md；docs/MVP.md；docs/BUSINESS_LOGIC.md；docs/CONTRACTS.md；docs/UX_SPEC.md; product/README.md 对应功能。
- 允许修改的文件: src/packages/script-compiler/, src/apps/web/src/base/, src/apps/server/, src/tests/unit/test_a08.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: 手工录入 short/minimal/skip，显示 diff，人工审核必讲/数字/依赖；在下一会话冻结；仅未来段可切换。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；A 独立闭环，基础实现先于增强。不扩大至 M5/M6。
- 输入与输出: full/候选→approved variants。
- 异常处理: 无合法候选保留 full；未审核拒绝。
- 测试命令: `python -m pytest src/tests/unit/test_a08.py -q`；`python src/scripts/validate_bundle.py`。
- 验收标准: mandatory、数字、依赖、未审和当前段锁定测试；能提供至少一合法 short。
- 失败后的备选方案: 无合法候选保留 full；未审核拒绝；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: 分支编辑/验证、样例；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: A13, A08.1。

### [ ] A08.1 · AI 压缩候选与改稿差异 （可选）
- Task ID: A08.1
- Owner: A
- Priority: P1
- Stage: M5
- Status: TODO
- Dependencies: A08,A07.1
- Objective: 多版本智能生成而非套壳。
- 必读文档: AGENTS.md；docs/MVP.md；docs/BUSINESS_LOGIC.md；docs/UX_SPEC.md；docs/DEPLOYMENT.md; product/README.md 对应功能。
- 允许修改的文件: src/packages/script-compiler/, src/packages/providers/, src/apps/web/src/base/, src/tests/integration/test_a08_1.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: 生成 full/short/minimal/skip 候选，提示 claim映射/时长与差异，必讲与关键数字人工审。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；A 独立闭环，基础实现先于增强。不得阻塞 M4。
- 输入与输出: full+目标→draft variants。
- 异常处理: 模型失败使用已审核旧版本，禁止实时未审应用。
- 测试命令: `python -m pytest src/tests/integration/test_a08_1.py -q`；`python src/scripts/validate_bundle.py`。
- 验收标准: 合法候选经人审可选；非法/数字变化测试；不虚报真实调用。
- 失败后的备选方案: 模型失败使用已审核旧版本，禁止实时未审应用；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: 候选生成与审核 UI；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: A15.1。

### [ ] A09 · 音频采集、VAD 与真实 ASR 
- Task ID: A09
- Owner: A
- Priority: P0
- Stage: M2
- Status: BLOCKED
- Dependencies: A05,A20
- Objective: 真实语音转录而非 mock。
- 必读文档: AGENTS.md；docs/MVP.md；docs/BUSINESS_LOGIC.md；docs/ARCHITECTURE.md；docs/DEPLOYMENT.md；docs/TESTING.md; product/README.md 对应功能。
- 允许修改的文件: src/packages/providers/, src/apps/server/, src/apps/web/src/base/, src/scripts/setup_models.py, src/tests/integration/test_a09.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: AudioWorklet 16k PCM/100ms，独立音频 WS/有界队列、RMS VAD；本地 sherpa 模型、partial/final 去重/epoch，记录 gap 与健康；真实模型许可。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；A 独立闭环，基础实现先于增强。不扩大至 M5/M6。
- 输入与输出: 麦克风 PCM→真实 TranscriptChunk。
- 异常处理: 拒绝权限/模型缺失/断流手动；不得偷换云。
- 测试命令: `python -m pytest src/tests/integration/test_a09.py -q`；`python src/scripts/validate_bundle.py`；按 TESTING 运行真实语音/设备评估，记录实际命令、退出码与证据；自动化不代替实测。
- 验收标准: 真实麦克风中英 final、连续采音、无重复与 gap 处理；模型来源/hash/许可记录；不以 fixture 当真实。
- 失败后的备选方案: 拒绝权限/模型缺失/断流手动；不得偷换云；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: ASR provider、采音客户端、真实 smoke 报告；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: A10, A19, C12.1。

### [ ] A10 · 基础实时跟稿与 coverage 
- Task ID: A10
- Owner: A
- Priority: P0
- Stage: M2
- Status: BLOCKED
- Dependencies: A07,A09
- Objective: 自动定位与证据独立。
- 必读文档: AGENTS.md；docs/MVP.md；docs/BUSINESS_LOGIC.md；docs/CONTRACTS.md；docs/TESTING.md; product/README.md 对应功能。
- 允许修改的文件: src/packages/providers/, src/packages/session-core/, src/apps/server/, src/tests/unit/test_a10.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: 按局部/全局窗口、lexical 打分、稳定/阈值实现；光标与 coverage 分离；跳段/回讲/脱稿及手动接管。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；A 独立闭环，基础实现先于增强。不扩大至 M5/M6。
- 输入与输出: final+context→Observation→Core event。
- 异常处理: 低分冻结光标；迟到/旧 epoch 拒绝；否定/数字不确认。
- 测试命令: `python -m pytest src/tests/unit/test_a10.py -q`；`python src/scripts/validate_bundle.py`。
- 验收标准: 固定用例及真实小样本报告，跳段未讲不算 covered，重复 final 幂等。
- 失败后的备选方案: 低分冻结光标；迟到/旧 epoch 拒绝；否定/数字不确认；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: BasicAlignment/CoverageProvider、测例；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: A11, A12, A19。

### [ ] A11 · 基础发言人识别 
- Task ID: A11
- Owner: A
- Priority: P0
- Stage: M2
- Status: BLOCKED
- Dependencies: A10
- Objective: 可靠交接并允许未知。
- 必读文档: AGENTS.md；docs/MVP.md；docs/BUSINESS_LOGIC.md；docs/CONTRACTS.md；docs/TESTING.md; product/README.md 对应功能。
- 允许修改的文件: src/packages/providers/, src/packages/session-core/, src/apps/server/, src/tests/unit/test_a11.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: 姓名/串场/顺序/页/段匹配，多证据切换、10s unknown、手动锁5s。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；A 独立闭环，基础实现先于增强。不扩大至 M5/M6。
- 输入与输出: final+context→IdentityObservation→speaker event。
- 异常处理: 串场只候选；矛盾/未知不归属证据。
- 测试命令: `python -m pytest src/tests/unit/test_a11.py -q`；`python src/scripts/validate_bundle.py`。
- 验收标准: 引用姓名/真实交接/换序/手动纠正测试通过；真实交接 smoke。
- 失败后的备选方案: 串场只候选；矛盾/未知不归属证据；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: BasicIdentityProvider、切换日志；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: A12, A19。

### [ ] A12 · 实时语速与个人/全组 ETA 
- Task ID: A12
- Owner: A
- Priority: P0
- Stage: M2
- Status: BLOCKED
- Dependencies: A10,A11
- Objective: 真实内容驱动预测。
- 必读文档: AGENTS.md；docs/MVP.md；docs/BUSINESS_LOGIC.md；docs/TESTING.md; product/README.md 对应功能。
- 允许修改的文件: src/packages/scheduler/, src/apps/server/, src/apps/web/src/base/, src/tests/unit/test_a12.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: 按语种单位、VAD、EMA α.25、pause prior，动态2s更新与区间，告警 hysteresis；最低时长不可知则 null。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；A 独立闭环，基础实现先于增强。不扩大至 M5/M6。
- 输入与输出: snapshot+final→Eta。
- 异常处理: 无样本 LOW，缺口/脱稿降低置信，不除零。
- 测试命令: `python -m pytest src/tests/unit/test_a12.py -q`；`python src/scripts/validate_bundle.py`。
- 验收标准: 210词算例、混合、暂停/风险节流通过；真实预测误差初测。
- 失败后的备选方案: 无样本 LOW，缺口/脱稿降低置信，不除零；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: RateEstimator/EtaEstimator、数值测试；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: A08, A13, A21, A16.2。

### [ ] A13 · 约束求解和压缩选择
- Task ID: A13
- Owner: A
- Priority: P0
- Stage: M3
- Status: BLOCKED
- Dependencies: A08,A12
- Objective: 在预算内最小信息损失。
- 必读文档: AGENTS.md；docs/MVP.md；docs/BUSINESS_LOGIC.md；docs/CONTRACTS.md；docs/TESTING.md; product/README.md 对应功能。
- 允许修改的文件: src/packages/scheduler/, src/apps/server/, src/tests/unit/test_a13.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: 有界枚举/branch-bound，mandatory、requires、锁定段、min budget/舒适速率约束；字典序目标，分配 slack，区分 INFEASIBLE/UNKNOWN。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；A 独立闭环，基础实现先于增强。不扩大至 M5/M6。
- 输入与输出: snapshot+plan+ETA→ScheduleResult。
- 异常处理: 无解仅提示，限时无合法解 UNKNOWN；不删必讲。
- 测试命令: `python -m pytest src/tests/unit/test_a13.py -q`；`python src/scripts/validate_bundle.py`。
- 验收标准: ≥20确定性用例硬约束100%；合法/无解/超时/边界都覆盖。
- 失败后的备选方案: 无解仅提示，限时无合法解 UNKNOWN；不删必讲；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: SchedulePolicy、求解对照 fixtures；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: A14, A21。

### [ ] A14 · 自动提案、多人确认与原子应用 
- Task ID: A14
- Owner: A
- Priority: P0
- Stage: M3
- Status: BLOCKED
- Dependencies: A13,A14.1
- Objective: 让调度真实生效但不自动改稿。
- 必读文档: AGENTS.md；docs/MVP.md；docs/BUSINESS_LOGIC.md；docs/CONTRACTS.md；docs/UX_SPEC.md; product/README.md 对应功能。
- 允许修改的文件: src/packages/session-core/, src/apps/server/, src/apps/web/src/base/, src/tests/integration/test_a14.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: 自动风险/主持请求触发；绑定 plan/state_rev/expiry；HOST及受影响成员 ACK；重验约束；提交 schedule.applied；撤回/拒绝。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；A 独立闭环，基础实现先于增强。不扩大至 M5/M6。
- 输入与输出: ScheduleResult→Proposal→命令→event。
- 异常处理: 过期/结构变化/预算失效拒绝重算；重复 ACK 幂等。
- 测试命令: `python -m pytest src/tests/integration/test_a14.py -q`；`python src/scripts/validate_bundle.py`。
- 验收标准: 过期/并发/拒绝/全部同意测试；真实压缩方案各端一致。
- 失败后的备选方案: 过期/结构变化/预算失效拒绝重算；重复 ACK 幂等；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: 提案事务/API、同步测试；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: A18, A21, A16.2, C10.2。

### [x] A14.1 · 手动预算草案与确认通路
- Task ID: A14.1
- Owner: A
- Priority: P0
- Stage: M1
- Status: DONE
- Dependencies: A05
- Objective: 先打通人工调度。
- 必读文档: AGENTS.md；docs/MVP.md；docs/BUSINESS_LOGIC.md；docs/CONTRACTS.md; product/README.md 对应功能。
- 允许修改的文件: src/packages/session-core/, src/apps/server/, src/apps/web/src/base/, src/tests/integration/test_a14_1.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: HOST 手动调整未来成员预算，验证总预算/min，成员确认，同一 Proposal/ACK 通路。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；A 独立闭环，基础实现先于增强。不扩大至 M5/M6。
- 输入与输出: manual budget→proposal→schedule.applied。
- 异常处理: 过期拒绝；历史不改；预算无解提示。
- 测试命令: `python -m pytest src/tests/integration/test_a14_1.py -q`；`python src/scripts/validate_bundle.py`。
- 验收标准: 两人批准后原子同步；不批准不改变；重复拒绝。
- 失败后的备选方案: 过期拒绝；历史不改；预算无解提示；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: 人工提案通路；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: A14, A16.1。

### [x] A15 · 基础项目工作台
- Task ID: A15
- Owner: A
- Priority: P0
- Stage: M0
- Status: DONE
- Dependencies: A04,A07
- Objective: 单人可手工准备真实演讲。
- 必读文档: AGENTS.md；docs/MVP.md；docs/UX_SPEC.md；docs/BUSINESS_LOGIC.md；docs/CONTRACTS.md; product/README.md 对应功能。
- 允许修改的文件: src/apps/web/src/base/, src/apps/web/src/, src/apps/server/, src/tests/e2e/test_a15.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: 本机 HTTP 项目/计划草案 API，成员/段落/论点/时间预算/审核冻结；错误定位；先不做 PPT。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；A 独立闭环，基础实现先于增强。不扩大至 M5/M6。
- 输入与输出: 用户手录→plan revision/session READY。
- 异常处理: 解析无依赖；错误保留输入。
- 测试命令: `python -m pytest src/tests/e2e/test_a15.py -q`；`python src/scripts/validate_bundle.py`；`npm --prefix src/apps/web run build`（A01 建立；B/C 独立预览用 fixtures 配置）。
- 验收标准: 浏览器手动创建、编辑、审核、冻结真实文本，无 ASR/LLM 运行。
- 失败后的备选方案: 解析无依赖；错误保留输入；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: 基础工作台、API 与 E2E；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: A05, A16。

### [ ] A15.1 · 完整工作台导入、审核与协同改稿 （可选）
- Task ID: A15.1
- Owner: A
- Priority: P1
- Stage: M5
- Status: TODO
- Dependencies: A06,A07.1,A08.1
- Objective: PPT/文本与候选版本一体化。
- 必读文档: AGENTS.md；docs/MVP.md；docs/UX_SPEC.md；docs/BUSINESS_LOGIC.md；docs/CONTRACTS.md; product/README.md 对应功能。
- 允许修改的文件: src/apps/web/src/base/, src/apps/server/, src/tests/e2e/test_a15_1.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: 导入/逐页关联、成员授权的草案编辑与版本冲突提示、差异审核；冻结版不可改。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；A 独立闭环，基础实现先于增强。不得阻塞 M4。
- 输入与输出: 文件/草案→新revision。
- 异常处理: 上传/冲突保留原稿，人工恢复。
- 测试命令: `python -m pytest src/tests/e2e/test_a15_1.py -q`；`python src/scripts/validate_bundle.py`；`npm --prefix src/apps/web run build`（A01 建立；B/C 独立预览用 fixtures 配置）。
- 验收标准: 真实文件与候选工作台流程，旧会话不变。
- 失败后的备选方案: 上传/冲突保留原稿，人工恢复；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: 完整产品工作台；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: 阶段验收 / G6（如适用）。

### [x] A15.2 · 主持快速试讲
- Task ID: A15.2
- Owner: A
- Priority: P0
- Stage: M0
- Status: DONE
- Dependencies: A15,A16
- Objective: 主持粘贴原稿后一次点击即可开始单人计时。
- 必读文档: AGENTS.md；docs/UX_SPEC.md；docs/CONTRACTS.md；README.md。
- 允许修改的文件: src/apps/server/rehearsal/、src/apps/web/src/、src/tests/e2e/、src/tests/integration/、README.md、docs/MVP.md、docs/DECISIONS.md、docs/TASK_INDEX.md、TODO.md、PROGRESS.md。
- 实现要求: 后台准备原稿版本并启动现有会话。默认单人 300 秒，使用现有采音同意与复盘。
- 设计约束: 主持权限，冻结契约，默认关闭采音和原音保存，创建和开场一次提交。
- 输入与输出: 一段原稿→已开始的单人试讲和复盘。
- 异常处理: 空稿和超限反馈，失败保稿，重复请求复用会话，麦克风不可用时继续计时。
- 测试命令: `python -m pytest src/tests -q`；`python src/scripts/validate_bundle.py`；`npm --prefix src/apps/web run build`。
- 验收标准: 登录、粘贴、一次开场，读到原稿并计时，拒绝麦克风后能结束及查看本次复盘。
- 失败后的备选方案: 保留原稿并允许重试，继续提供完整的项目工作台。
- 交付物: 主持快速入口、后端事务、权限和浏览器验收记录。
- 后续关联任务: A21。

### [x] A15.3 · 快速试讲音频文件测试 （可选）
- Task ID: A15.3
- Owner: A
- Priority: P1
- Stage: M5
- Status: DONE
- Dependencies: A15.2
- Objective: 在快速试讲页面直接用本地录音测试识别、计时和复盘。
- 必读文档: AGENTS.md；docs/CONTRACTS.md；docs/TESTING.md；README.md。
- 允许修改的文件: src/apps/web/、src/apps/server/rehearsal/audio.py、src/tests/e2e/、README.md、docs/TASK_INDEX.md、TODO.md、PROGRESS.md。
- 实现要求: 用户同意后以原速将所选 WAV/MP3 经现有 PCM 连接送本地识别，结束时提交最后一段，复盘标出文件来源。
- 设计约束: 复用主持权限和音频同意，保持共享契约，文件测试不保存原音，不计为物理麦克风验收。
- 输入与输出: 授权的 WAV/MP3→现场转录、带文件输入标识的复盘。
- 异常处理: 无法解码、超限、停止、断流时提供反馈，允许重试并继续试讲计时。
- 测试命令: `python -m pytest src/tests -q`；`python src/scripts/validate_bundle.py`；`npm --prefix src/apps/web run build`。
- 验收标准: 浏览器正常入口选择录音并走真实模型，现场和复盘有转录，无需麦克风和原音落盘；无效文件可重试。
- 失败后的备选方案: 继续计时，选择其他文件或改用麦克风。
- 交付物: 快速试讲入口、复盘来源标记和浏览器验收记录。
- 后续关联任务: A21。

### [x] A15.4 · 离线路演与快速试讲素材 （可选）
- Task ID: A15.4
- Owner: A
- Priority: P1
- Stage: M5
- Status: DONE
- Dependencies: A15.3
- Objective: 在没有服务、登录、网络与采音权限时也可展示四人路演案例，并提供单人试讲样稿。
- 必读文档: AGENTS.md、product/demo.md、docs/A_VERIFICATION.md、docs/UX_SPEC.md。
- 允许修改的文件: product/roadshow/、product/demo.md、README.md、src/tests/e2e/test_a15_4.py、docs/TASK_INDEX.md、TODO.md、PROGRESS.md。
- 实现要求: 双击本地文件，支持自动播放、手动推进和讲解稿。提供可独立放映的演示文稿。
- 设计约束: 全程标记 SIMULATION，不接入真实会话，不读取凭据，不打包真人录音，不改变验收门槛。
- 输入与输出: PRD 四人十分钟示例、原创样稿和验证记录，输出离线文件与使用说明。
- 异常处理: 拒绝调整时保留原稿和原预算，浏览器受限时改用演示文稿。
- 测试命令: `python -m pytest src/tests/e2e/test_a15_4.py -q --browser-channel msedge`、`python src/scripts/validate_bundle.py`，逐页检查演示文稿。
- 验收标准: 断网单文件可播放及重置，确认前后预算正确，演示文稿有备注，样稿可直接使用。
- 失败后的备选方案: 手动翻页讲解，实际工作台缺模型时只计时。
- 交付物: 本地离线演示、演示文稿和试讲素材。
- 后续关联任务: A21 现场验收独立进行。

### [x] A15.5 · 正式入口内置模拟讲稿与 PPT （可选）
- Task ID: A15.5
- Owner: A
- Priority: P1
- Stage: M5
- Status: DONE
- Dependencies: A15.2
- Objective: 从未登录首页和已登录快速试讲一键进入可自动播放的四人模拟演示。
- 必读文档: AGENTS.md、product/README.md、docs/UX_SPEC.md、docs/DECISIONS.md。
- 允许修改的文件: src/apps/web/src/、src/apps/web/standalone/export-demo.mjs、product/interactive/、src/tests/e2e/test_a15_5.py、README.md、docs/TASK_INDEX.md、docs/DECISIONS.md、TODO.md、PROGRESS.md。
- 实现要求: 内置有出处的本地幻灯片和配套中文讲稿，演示跟稿、超时、团队确认、换人和复盘。支持拖动进度、暂停、手动切换、重播以及随时模拟忘词、变速和脱稿，按设备能力本地合成旁白。
- 设计约束: 全程标记 SIMULATION，无需主持凭据、外网、麦克风或真实会话，保留原有试讲入口。
- 输入与输出: 本地演示材料和预设情景，输出独立的模拟演示页面。
- 异常处理: 拒绝调整保留预算与原稿，退出不丢失已输入的试讲稿。
- 测试命令: `node src/apps/web/standalone/export-demo.mjs`、`npm.cmd --prefix src/apps/web run build`、`python -m pytest src/tests/e2e/test_a15_5.py -q --browser-channel msedge`、`python src/scripts/validate_bundle.py`。
- 验收标准: 两种首页均可一键播放，拖动进度后稿件、字幕与 PPT 匹配，异常可触发和恢复，接受与拒绝结果正确，桌面和手机可操作，演示无业务请求。
- 失败后的备选方案: 手动翻页，保留离线路演材料。
- 交付物: 正式入口、模拟播放器、同源单文件离线版、来源说明与浏览器回归测试。
- 后续关联任务: A21 仍需独立实测。

### [x] A15.6 · 多角色联动模拟演示
- Task ID: A15.6
- Owner: A
- Priority: P1
- Stage: M5
- Status: DONE
- Dependencies: A15.5
- Objective: 用同一场星际演讲演示各角色的决策、同步与证据。
- 必读文档: docs/MULTI_ROLE_DEMO.md、docs/UX_SPEC.md。
- 允许修改的文件: src/apps/web/src/demo/、src/apps/web/standalone/export-demo.mjs、src/tests/e2e/test_a15_6.py、product/interactive/、README.md、docs/a15-6/、docs/DECISIONS.md、docs/TASK_INDEX.md、TODO.md、PROGRESS.md。
- 实现要求: 同源导览与交互、分支计时、故障注入、隔离投影与事件复盘。
- 设计约束: 纯本地模拟，不接真实会话、网络或采音，场控只读。
- 输入与输出: 虚构素材和操作记录，输出各角色视图与演示复盘。
- 异常处理: 无解、拒绝、失效不换稿，断线禁用投票，无语音保留字幕。
- 测试命令: npm.cmd --prefix src/apps/web run build、node src/apps/web/standalone/export-demo.mjs、python -m pytest src/tests/e2e/test_a15_5.py src/tests/e2e/test_a15_6.py --browser-channel msedge、python src/scripts/validate_bundle.py。
- 验收标准: 角色联动、分支回放、断网单文件、桌面手机截图与用时对照。
- 失败后的备选方案: 保留原图书馆离线路演。
- 交付物: 多角色演示、单文件与验收记录。
- 后续关联任务: A21 不计入模拟结果。

### [ ] A16.3 · 四人样稿与现场决策提示
- Task ID: A16.3
- Owner: A
- Priority: P1
- Stage: M5
- Status: BLOCKED
- Dependencies: A15.2,A16.2,A18
- Objective: 从快速试讲进入四人排练，展示决策与核对依据。
- 必读文档: docs/FINAL_SPRINT_REVIEW.md、docs/UX_SPEC.md。
- 允许修改的文件: src/apps/web/src/base/、src/tests/e2e/test_a16_3.py、README.md、docs/a16-3/、docs/TASK_INDEX.md、docs/DECISIONS.md、TODO.md、PROGRESS.md。
- 实现要求: 示例、四人草稿、预算时间轴、开场检查、个人稿件对照与复盘提示。
- 设计约束: 权限和确认流程不变，增强可关闭。
- 输入与输出: 现有角色视图与计划，输出本地可核验提示。
- 异常处理: 信息不足回退原文或提示人工检查。
- 测试命令: npm.cmd --prefix src/apps/web run build、python -m pytest src/tests/e2e/test_a16_3.py --browser-channel msedge、python src/scripts/validate_bundle.py。
- 验收标准: 空稿可填，模板可审核冻结，预算与个人对照准确，投影隔离。
- 失败后的备选方案: 使用原手动录入和审批。
- 交付物: 页面、浏览器测试与演示说明。
- 后续关联任务: A21 另验。

### [x] A15.7 · 首页与 60 秒四人路演主线
- Task ID: A15.7
- Owner: A
- Priority: P1
- Stage: M5
- Status: DONE
- Dependencies: A15.6
- Objective: 让首次访问者看到超时风险、具体删改和确认结果，并直接找到团队排练。
- 必读文档: AGENTS.md、docs/UX_DELIVERY.md、docs/UX_SPEC.md、docs/FAILURE_POLICY.md。
- 允许修改的文件: src/apps/web/src/main.tsx、src/apps/web/src/base/QuickRehearsal.tsx、src/apps/web/src/base/style.css、src/apps/web/src/demo/、src/apps/web/standalone/、product/interactive/、README.md、src/tests/e2e/test_a15_{5,6,7}.py、docs/a15-7/、docs/DECISIONS.md、本任务状态与进度。
- 实现要求: 首页区分登录态。站内与单文件共用黑客松自习室案例，旧星际多角色体验移入自由探索，保留原测试行为。
- 设计约束: 保留服务端权限、审批、隐私和原有功能，模拟隔离，不改变 M4 或上游状态。
- 输入与输出: 四人时间和审核稿节选 → 风险、成员对照、最后一票、分支结果及排练入口。
- 异常处理: 无声有字幕，拒绝或到期不换稿，退出返回原草稿。
- 测试命令: node src/apps/web/standalone/export-demo.mjs、npm.cmd --prefix src/apps/web run build、python -m pytest src/tests/e2e/test_a15_5.py src/tests/e2e/test_a15_6.py src/tests/e2e/test_a15_7.py src/tests/e2e/test_a15_2.py -q --browser-channel msedge、python src/scripts/validate_bundle.py、git diff --check。
- 验收标准: 两种首页与断网文件可直接观看，决策帧至多 5 个可见按钮，接管不代投，手机可用，模拟全程标识、无业务请求或采音。
- 失败后的备选方案: 按 README 指向现有离线路演，保留旧互动入口。
- 交付物: 首页、可双击单文件、分支截图和测试记录。
- 后续关联任务: A15.8、A15.9。

### [x] A15.8 · 三步引导准备团队排练
- Task ID: A15.8
- Owner: A
- Priority: P1
- Stage: M5
- Status: DONE
- Dependencies: A15.7,A15,A07,A16
- Objective: 减少建房前反复切换，保留逐份审核和定稿确认。
- 必读文档: AGENTS.md、docs/UX_DELIVERY.md、docs/UX_SPEC.md、docs/FAILURE_POLICY.md。
- 允许修改的文件: src/apps/web/src/main.tsx、src/apps/web/src/base/QuickRehearsal.tsx、src/apps/web/src/base/Workbench.tsx、src/apps/web/src/base/Setup*、src/apps/web/src/base/style.css、src/tests/e2e/test_a15_8.py、README.md、docs/a15-8/、docs/DECISIONS.md、本任务状态与进度。
- 实现要求: 准备讲稿、确认分工、邀请开始，复用项目与房间接口。审核完定位下一份，保留高级编辑。
- 设计约束: 保留服务端权限、审批、隐私和原有功能，模拟隔离，不改变 M4 或上游状态。
- 输入与输出: 空白、粘贴或四人样稿 → 已核定的分工、可邀请的房间。
- 异常处理: 未保存、时间差额、未审、保存或建房失败可恢复，不能绕过冻结或重复建房。
- 测试命令: npm.cmd --prefix src/apps/web run build、python -m pytest src/tests/e2e/test_a15_8.py src/tests/e2e/test_a15.py src/tests/e2e/test_a15_2.py src/tests/e2e/test_a16.py src/tests/e2e/test_a16_3.py -q --browser-channel msedge、python src/scripts/validate_bundle.py、git diff --check。
- 验收标准: 登录首页到样稿首份可核对稿件至多 3 次点击，完整稿单独可练，7 份全审无需逐次跳树，拒绝授权仍可手动。
- 失败后的备选方案: 保留原工作台完整操作。
- 交付物: 引导页、点击数对照、异常回归。
- 后续关联任务: A16.4。

### [x] A16.4 · 主持与候场成员首屏减负
- Task ID: A16.4
- Owner: A
- Priority: P1
- Stage: M5
- Status: DONE
- Dependencies: A16,A17
- Objective: 用既有基础角色数据突出当前发言、时间风险和待确认动作。
- 必读文档: AGENTS.md、docs/UX_DELIVERY.md、docs/UX_SPEC.md、docs/FAILURE_POLICY.md。
- 允许修改的文件: src/apps/web/src/base/HostRoom.tsx、src/apps/web/src/base/HostActions.tsx、src/apps/web/src/base/RoomViews.tsx、src/apps/web/src/base/TeamBrief.tsx、src/apps/web/src/base/style.css、src/apps/web/src/base/teamBrief.css、src/tests/e2e/test_a16_4.py、docs/a16-4/、docs/DECISIONS.md、本任务状态与进度。
- 实现要求: 主持优先风险和发言，成员优先上台时间、删改、下一句和投票。时间轴与完整对照可展开。
- 设计约束: 保留服务端权限、审批、隐私和原有功能，模拟隔离，不改变 M4 或上游状态。
- 输入与输出: 既有角色视图 → 适合现场使用的本机首屏。仅调整布局文案，不接管 A16.1–A16.3 的同步、算法和验收。
- 异常处理: 低置信度不报精确预测，过期、撤回、拒绝或断线不误换稿。
- 测试命令: npm.cmd --prefix src/apps/web run build、python -m pytest src/tests/e2e/test_a16_4.py src/tests/e2e/test_a16.py src/tests/e2e/test_a16_1.py src/tests/e2e/test_a16_2.py src/tests/e2e/test_a16_3.py src/tests/e2e/test_a17.py -q --browser-channel msedge、python src/scripts/validate_bundle.py、git diff --check。
- 验收标准: 主持 1280×720、成员 390×844 关键操作不滚动，模拟上台倒计时与提案期限可区分，增强关闭可用，投影无私密信息。
- 失败后的备选方案: 还原原基础布局，保持权限与服务端提交逻辑。
- 交付物: 双窗口对照截图、键盘和失效状态回归。
- 后续关联任务: A15.9，A21 独立实测。

### [x] A15.9 · 路演材料一致性及真实能力举证
- Task ID: A15.9
- Owner: A
- Priority: P1
- Stage: M5
- Status: DONE
- Dependencies: A15.7,A15.4,A15.3,A16.4
- Objective: 从主故事过渡到可复验的真实产品操作。
- 必读文档: AGENTS.md、docs/UX_DELIVERY.md、docs/UX_SPEC.md、docs/FAILURE_POLICY.md。
- 允许修改的文件: product/roadshow/、product/demo.md、README.md、src/tests/e2e/test_a15_9.py、docs/a15-9/、docs/DECISIONS.md、本任务状态与进度。
- 实现要求: 校对备用 HTML、PPT 备注和试讲稿。分别给出模拟、合成样音本地识别、双窗口同步与多人实测的依据及限制。
- 设计约束: 保留服务端权限、审批、隐私和原有功能，模拟隔离，不改变 M4 或上游状态。
- 输入与输出: 已验证材料 → 同一组分工、数字、必讲句及可复现演示步骤。
- 异常处理: 模型缺失演示手动功能，现场失败切标明模拟的备用文件。
- 测试命令: npm.cmd --prefix src/apps/web run build、python -m pytest src/tests/e2e/test_a15_9.py src/tests/e2e/test_a15_4.py src/tests/e2e/test_a15_7.py src/tests/e2e/test_a16_4.py -q --browser-channel msedge、python src/scripts/validate_bundle.py、git diff --check。
- 验收标准: 逐页核对 PPT 与备注、断网播放，预测与模拟结果分列，所有实测陈述有来源，未验证项明确待验。
- 失败后的备选方案: 保留已验明的离线材料和限制说明。
- 交付物: 路演包、证据清单和逐页检查记录。
- 后续关联任务: A21 仍需独立验收。

### [ ] A18.1 · 用复盘证据指导下一轮练习
- Task ID: A18.1
- Owner: A
- Priority: P1
- Stage: M5
- Status: TODO
- Dependencies: A18
- Objective: 让主持能判断拖时段、核对必讲句并找到下一轮练习重点。
- 必读文档: AGENTS.md、docs/UX_DELIVERY.md、docs/UX_SPEC.md、docs/FAILURE_POLICY.md。
- 允许修改的文件: src/apps/web/src/base/Replay.tsx、src/apps/web/src/base/style.css、src/tests/e2e/test_a18_1.py、docs/a18-1/、docs/DECISIONS.md、本任务状态与进度。
- 实现要求: 基于现有复盘记录展示可跳转的证据与建议，保留原时间线和专业入口。
- 设计约束: 保留服务端权限、审批、隐私和原有功能，模拟隔离，不改变 M4 或上游状态。
- 输入与输出: 已获授权的复盘 → 可追溯的练习建议。
- 异常处理: 缺证据时标明无法判断，拒绝录音时不要求音轨。
- 测试命令: npm.cmd --prefix src/apps/web run build、python -m pytest src/tests/e2e/test_a18_1.py src/tests/e2e/test_a16_3.py -q --browser-channel msedge、python src/scripts/validate_bundle.py、git diff --check。
- 验收标准: 每条判断可查来源，推断、定稿与缺失分开，不改历史，不扩大音频权限。
- 失败后的备选方案: 保留基础时间线和手动核对。
- 交付物: 复盘摘要、缺失证据与权限测试。
- 后续关联任务: A21 独立验收。

### [x] A15.10 · 现场协作路演
- Task ID: A15.10
- Owner: A
- Priority: P1
- Stage: M5
- Status: DONE
- Dependencies: A16.4,A15.8
- Objective: 用真实排练展示项目自身、各端权限与可复核工程量。
- 允许修改的文件: src/apps/web/src/main.tsx、src/apps/web/src/base/、src/apps/web/vite.config.ts、src/tests/e2e/test_a15_10.py、docs/a15-10/、README.md、TODO.md、PROGRESS.md、docs/DECISIONS.md。
- 必读文档: AGENTS.md、docs/a15-10/README.md、docs/CONTRACTS.md、docs/TESTING.md。
- 实现要求: 主持审核三段四稿后建房，分别邀请讲者和投影。主持提议缩短 15 秒，讲者独立选择同意或拒绝，结束后回看本场事件。
- 设计约束: 既有服务器权限和确认规则保持不变。投影隔离，主持不能代为确认，手动计时与语音预测分开。
- 输入与输出: 示例讲稿、角色邀请和实际操作生成会话事件、预算和复盘。
- 异常处理: 拒绝或超时保留原稿。支持撤回、重提、刷新恢复，邀请凭据不能出现在投影上。
- 测试命令: 「npm --prefix src/apps/web run build」及「python -m pytest src/tests/e2e/test_a15_10.py -q --browser-channel msedge」。
- 验收标准: 验证讲者同意、拒绝、投影隔离、复盘和独立窗口的主持权限隔离。
- 失败后的备选方案: 返回完整主持台或离线模拟演示，说明真实协作未验证。
- 交付物: 现场协作路演入口、端到端测试与 docs/a15-10/README.md。
- 后续关联任务: A21 真实设备与语音验收单独进行。

### [x] A15.11 · 全场多角色操作与本机音频交接
- Task ID: A15.11
- Owner: A
- Priority: P1
- Stage: M5
- Status: DONE
- Dependencies: A15.10
- Objective: 总控可切换角色；独立分享体验；发言交接重置采音和保留选择。
- 允许修改的文件: src/apps/web/、src/packages/session-core/、src/apps/server/rehearsal/{audio,main}.py、src/tests/e2e/test_a15_11.py、src/tests/unit/test_a15_11_consent.py、product/director/、docs/a15-11/、README.md、TODO.md、PROGRESS.md、docs/DECISIONS.md。
- 必读文档: AGENTS.md、docs/a15-11/README.md、docs/a15-10/README.md、docs/CONTRACTS.md、docs/TESTING.md。
- 实现要求: 在服务端演示房切换角色，支持离线分享页。操作视角和台上发言人分别控制，换发言人后重新选择本机采音方式。
- 设计约束: 录音默认关闭。本机音频留在当前设备，角色授权保持隔离。离线模拟与服务器会话分开说明。
- 输入与输出: 角色选择、发言人交接和明确的音频选择，输出分角色视图、本场事件及用户主动保留的本机片段。
- 异常处理: 拒绝授权或缺少设备可继续手动演示，换人停采并重置授权。
- 测试命令: 「npm --prefix src/apps/web run build」及「python -m pytest src/tests/unit/test_a15_11_consent.py src/tests/e2e/test_a15_11.py src/tests/e2e/test_a15_10.py -q」。
- 验收标准: 构建通过，断网分享页及服务端多角色可切换，交接后旧音轨停止，A15.10 回归通过。
- 失败后的备选方案: 关闭本机音频，使用现场路演独立窗口和手动计时。
- 交付物: 总控、分享页、授权交接测试及 docs/a15-11/README.md。
- 后续关联任务: A21 的真实设备验收另行记录。

### [x] A16 · 基础本机主控与成员视图
- Task ID: A16
- Owner: A
- Priority: P0
- Stage: M0
- Status: DONE
- Dependencies: A15,A03
- Objective: 单端完整手动运行。
- 必读文档: AGENTS.md；docs/MVP.md；docs/UX_SPEC.md；docs/CONTRACTS.md；docs/BUSINESS_LOGIC.md; product/README.md 对应功能。
- 允许修改的文件: src/apps/web/src/base/, src/apps/server/, src/tests/e2e/test_a16.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: 本机主持端通过 HTTP command/快照，计时、开始/暂停/结束、选择发言人/段落；成员基础只读视图；无多人依赖。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；A 独立闭环，基础实现先于增强。不扩大至 M5/M6。
- 输入与输出: 计划→RUNNING→ENDED。
- 异常处理: 错误/低置信手动，暂停不计时。
- 测试命令: `python -m pytest src/tests/e2e/test_a16.py -q`；`python src/scripts/validate_bundle.py`；`npm --prefix src/apps/web run build`（A01 建立；B/C 独立预览用 fixtures 配置）。
- 验收标准: 单端手动闭环和刷新恢复 E2E；原始稿不变。
- 失败后的备选方案: 错误/低置信手动，暂停不计时；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: 本机控制台/成员视图；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: A05。

### [ ] A16.1 · 多端主持/成员视图与离线 
- Task ID: A16.1
- Owner: A
- Priority: P0
- Stage: M1
- Status: BLOCKED
- Dependencies: A05,A14.1
- Objective: 将本机基础视图联网。
- 必读文档: AGENTS.md；docs/MVP.md；docs/UX_SPEC.md；docs/CONTRACTS.md；docs/FAILURE_POLICY.md; product/README.md 对应功能。
- 允许修改的文件: src/apps/web/src/base/, src/apps/server/, src/tests/e2e/test_a16_1.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: 角色加入、快照/实时变化、成员确认、离线缓存和估计计时；公开/私密隔离。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；A 独立闭环，基础实现先于增强。不扩大至 M5/M6。
- 输入与输出: role view/command→实时UI。
- 异常处理: 断线只读，过期不自动提交。
- 测试命令: `python -m pytest src/tests/e2e/test_a16_1.py -q`；`python src/scripts/validate_bundle.py`；`npm --prefix src/apps/web run build`（A01 建立；B/C 独立预览用 fixtures 配置）。
- 验收标准: 两物理设备小规模验证、browser E2E 重连与权限。
- 失败后的备选方案: 断线只读，过期不自动提交；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: 多人基础 UI；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: A16.2。

### [ ] A16.2 · 实时跟稿、ETA 与干预界面 
- Task ID: A16.2
- Owner: A
- Priority: P0
- Stage: M3
- Status: BLOCKED
- Dependencies: A16.1,A14,A12
- Objective: 完整正式/排练操作闭环。
- 必读文档: AGENTS.md；docs/MVP.md；docs/UX_SPEC.md；docs/BUSINESS_LOGIC.md；docs/CONTRACTS.md; product/README.md 对应功能。
- 允许修改的文件: src/apps/web/src/base/, src/apps/server/, src/tests/e2e/test_a16_2.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: 显示真实 transcript/光标、预算/区间/置信、单提示、确认差异与节约、手动接管。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；A 独立闭环，基础实现先于增强。不扩大至 M5/M6。
- 输入与输出: role views/ETA→界面与确认命令。
- 异常处理: 低置信/ASR失效冻结高亮；不暴露投影。
- 测试命令: `python -m pytest src/tests/e2e/test_a16_2.py -q`；`python src/scripts/validate_bundle.py`；`npm --prefix src/apps/web run build`（A01 建立；B/C 独立预览用 fixtures 配置）。
- 验收标准: 真实超时触发、确认、各端同步；UI 状态 E2E。
- 失败后的备选方案: 低置信/ASR失效冻结高亮；不暴露投影；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: 基础实时控制 UI；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: A18, A21。

### [x] A17 · 独立公开投影与手动翻页
- Task ID: A17
- Owner: A
- Priority: P0
- Stage: M1
- Status: DONE
- Dependencies: A05
- Objective: 真实角色隔离。
- 必读文档: AGENTS.md；docs/MVP.md；docs/UX_SPEC.md；docs/CONTRACTS.md; product/README.md 对应功能。
- 允许修改的文件: src/apps/web/src/base/, src/apps/server/, src/tests/e2e/test_a17.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: 独立显示路由与白名单 PublicView，M1 仅公共标题/页码；HOST 翻页。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；A 独立闭环，基础实现先于增强。不扩大至 M5/M6。
- 输入与输出: slide.set→public page。
- 异常处理: 无幻灯片公开标题；断线标状态。
- 测试命令: `python -m pytest src/tests/e2e/test_a17.py -q`；`python src/scripts/validate_bundle.py`；`npm --prefix src/apps/web run build`（A01 建立；B/C 独立预览用 fixtures 配置）。
- 验收标准: 网络 payload 无私密字段；实际两个浏览器页码同步；观众不能改页。
- 失败后的备选方案: 无幻灯片公开标题；断线标状态；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: 投影端、安全 E2E；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: A21, A17.1。

### [ ] A17.1 · 真实 PPT/PDF 投影渲染 （可选）
- Task ID: A17.1
- Owner: A
- Priority: P1
- Stage: M5
- Status: TODO
- Dependencies: A06,A17
- Objective: 在公共页面显示真实幻灯片。
- 必读文档: AGENTS.md；docs/MVP.md；docs/UX_SPEC.md；docs/DEPLOYMENT.md; product/README.md 对应功能。
- 允许修改的文件: src/apps/web/src/base/, src/apps/server/, src/tests/e2e/test_a17_1.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: PDF.js逐页渲染/授权公开资源，页码同步；PPTX不保证动画，用户转PDF。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；A 独立闭环，基础实现先于增强。不得阻塞 M4。
- 输入与输出: 页资产→公开投影。
- 异常处理: 无法渲染回公开标题/手动翻页。
- 测试命令: `python -m pytest src/tests/e2e/test_a17_1.py -q`；`python src/scripts/validate_bundle.py`；`npm --prefix src/apps/web run build`（A01 建立；B/C 独立预览用 fixtures 配置）。
- 验收标准: 真实文件显示正确页，无私密 payload；缺文件可降级。
- 失败后的备选方案: 无法渲染回公开标题/手动翻页；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: 幻灯片显示 adapter；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: 阶段验收 / G6（如适用）。

### [ ] A18 · 基础复盘及脱敏导出 
- Task ID: A18
- Owner: A
- Priority: P0
- Stage: M4
- Status: BLOCKED
- Dependencies: A14,A16.2,A04
- Objective: 完整事件证据闭环。
- 必读文档: AGENTS.md；docs/MVP.md；docs/BUSINESS_LOGIC.md；docs/TESTING.md；docs/UX_SPEC.md; product/README.md 对应功能。
- 允许修改的文件: src/apps/server/, src/apps/web/src/base/, src/packages/session-core/, src/tests/integration/test_a18.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: 按 seq replay，显示时间、身份、转录、coverage/干预；JSON/文本导出，媒体索引可空。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；A 独立闭环，基础实现先于增强。不扩大至 M5/M6。
- 输入与输出: 事件流→ReplayBundle/report。
- 异常处理: 无音频/删媒体仍事件浏览；缺口标注。
- 测试命令: `python -m pytest src/tests/integration/test_a18.py -q`；`python src/scripts/validate_bundle.py`。
- 验收标准: 确定性重放、真实结束后复盘和权限测试；无虚构证据。
- 失败后的备选方案: 无音频/删媒体仍事件浏览；缺口标注；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: 复盘、导出、事件报告；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: A21, C12.2。

### [ ] A19 · 基础 provider 选择、feature flags 与回退
- Task ID: A19
- Owner: A
- Priority: P0
- Stage: M4
- Status: BLOCKED
- Dependencies: A02,A09,A10,A11
- Objective: 移除增强不影响主干。
- 必读文档: AGENTS.md；docs/MVP.md；docs/ARCHITECTURE.md；docs/EXTENSIONS.md；docs/FAILURE_POLICY.md; product/README.md 对应功能。
- 允许修改的文件: src/packages/providers/, src/apps/server/, src/apps/web/src/base/, .env.example, src/tests/integration/test_a19.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: 静态映射、健康状态、依赖注入、超时退回 basic；无动态插件框架。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；A 独立闭环，基础实现先于增强。不扩大至 M5/M6。
- 输入与输出: 配置/provider→READY/FAILED+baseline。
- 异常处理: 缺插件/不兼容自动禁用，日志与 UI 明示。
- 测试命令: `python -m pytest src/tests/integration/test_a19.py -q`；`python src/scripts/validate_bundle.py`。
- 验收标准: 全部 flags off 独立运行；异常 provider 回退测试。
- 失败后的备选方案: 缺插件/不兼容自动禁用，日志与 UI 明示；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: provider 注册、flags、回退测试；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: A21, B07, C13。

### [x] A20 · 隐私、权限与同意
- Task ID: A20
- Owner: A
- Priority: P0
- Stage: M2
- Status: DONE
- Dependencies: A05
- Objective: 采音前满足隐私安全。
- 必读文档: AGENTS.md；docs/MVP.md；docs/DEPLOYMENT.md；docs/FAILURE_POLICY.md；docs/CONTRACTS.md; product/README.md 对应功能。
- 允许修改的文件: src/apps/server/, src/apps/web/src/base/, src/packages/session-core/, .env.example, src/tests/integration/test_a20.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: 同意状态/撤销、录音默认关、token/Origin/上传约束、导出/删除、秘密隔离；未经同意拒绝 audio WS。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；A 独立闭环，基础实现先于增强。不扩大至 M5/M6。
- 输入与输出: 授权/删除命令→受控状态/删除证据。
- 异常处理: 权限拒绝允许手动；撤销停止音频；删除需确认。
- 测试命令: `python -m pytest src/tests/integration/test_a20.py -q`；`python src/scripts/validate_bundle.py`。
- 验收标准: 未同意无采音/落盘、公开响应无秘密、删除验证；M2 A09 前完成。
- 失败后的备选方案: 权限拒绝允许手动；撤销停止音频；删除需确认；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: 权限与隐私测试、配置；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: A09, A21。

### [ ] A21 · M4 真实端到端、部署与降级 
- Task ID: A21
- Owner: A
- Priority: P0
- Stage: M4
- Status: BLOCKED
- Dependencies: A18,A19,A20,A17,A16.2,A14,A13,A12,A05,A15.2
- Objective: 主导者独立真实完整 MVP。
- 必读文档: AGENTS.md；docs/MVP.md；docs/MVP.md；docs/TESTING.md；docs/DEPLOYMENT.md；docs/FAILURE_POLICY.md; product/README.md 对应功能。
- 允许修改的文件: README.md, src/README.md, product/README.md, src/scripts/, src/tests/, docs/DEPLOYMENT.md, product/demo.md, src/tests/e2e/test_a21.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: 全增强关闭，从干净环境部署；真实 ASR、真实两台以上设备、4终端、超时自动提案确认、断线与手动、复盘；收集量化与许可证据；最终发布 G6 另核。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；A 独立闭环，基础实现先于增强。不扩大至 M5/M6。
- 输入与输出: 真实设备/材料→报告、可复现运行。
- 异常处理: 任何硬门槛失败 BLOCKED；无设备/授权不得冒充。
- 测试命令: `python -m pytest src/tests/e2e/test_a21.py -q`；`python src/scripts/validate_bundle.py`；`npm --prefix src/apps/web run build`（A01 建立；B/C 独立预览用 fixtures 配置）；按 TESTING 运行真实语音/设备评估，记录实际命令、退出码与证据；自动化不代替实测。
- 验收标准: M4/G2/G4/G5 全通过；测试指标与真实证据齐全；无 B/C 依赖。
- 失败后的备选方案: 任何硬门槛失败 BLOCKED；无设备/授权不得冒充；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: 发布运行说明、测试报告、演示证据；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: A06, A07.1。


## B · 感知增强

### [ ] B01 · 感知测试工具与语料 （可选）
- Task ID: B01
- Owner: B
- Priority: P1
- Stage: M5
- Status: BLOCKED
- Dependencies: A02
- Objective: 离开主干独立评估。
- 必读文档: AGENTS.md；docs/MVP.md；docs/TESTING.md；docs/TEAM.md；docs/CONTRACTS.md; product/README.md 对应功能。
- 允许修改的文件: src/plugins/perception/, src/tests/fixtures/b/, src/tests/unit/test_b01.py, src/scripts/evaluate.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: 采集同意语料，session split、标注、评估 CLI 与基线接口；私有音频不提交。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；只读 Core、fixture 独立测试、增强默认关闭，不改其他成员路径。不得阻塞 M4。
- 输入与输出: fixtures/私有标注→评估报告。
- 异常处理: 无真实语料只做工具，真实验收 BLOCKED。
- 测试命令: `python -m pytest src/tests/unit/test_b01.py -q`；`python src/scripts/validate_bundle.py`。
- 验收标准: 可重复跑 split/指标；留出集隔离，合成明确标记。
- 失败后的备选方案: 无真实语料只做工具，真实验收 BLOCKED；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: 评估工具、匿名标注模板；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: B02, B03, B06。

### [ ] B02 · 声纹 enrollment 与 embedding （可选）
- Task ID: B02
- Owner: B
- Priority: P1
- Stage: M5
- Status: BLOCKED
- Dependencies: A02,B01
- Objective: 身份辅助且未知拒识。
- 必读文档: AGENTS.md；docs/MVP.md；docs/BUSINESS_LOGIC.md；docs/TESTING.md；docs/DEPLOYMENT.md; product/README.md 对应功能。
- 允许修改的文件: src/plugins/perception/, src/tests/unit/test_b02.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: 预训练 embedding、本地自愿录20–40s，候选 cosine 与阈值开发集校准；未知拒识、删除。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；只读 Core、fixture 独立测试、增强默认关闭，不改其他成员路径。不得阻塞 M4。
- 输入与输出: 真实语音→候选 score。
- 异常处理: null/未知；许可不明禁用；无匹配不强选。
- 测试命令: `python -m pytest src/tests/unit/test_b02.py -q`；`python src/scripts/validate_bundle.py`。
- 验收标准: 独立参考/留出、unknown 评估、隐私删除；报告实测。
- 失败后的备选方案: null/未知；许可不明禁用；无匹配不强选；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: speaker provider、报告；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: B04, B06。

### [ ] B03 · SemanticAlignmentProvider （可选）
- Task ID: B03
- Owner: B
- Priority: P1
- Stage: M5
- Status: BLOCKED
- Dependencies: A02,B01
- Objective: 提升改写与脱稿恢复。
- 必读文档: AGENTS.md；docs/MVP.md；docs/BUSINESS_LOGIC.md；docs/CONTRACTS.md；docs/TESTING.md; product/README.md 对应功能。
- 允许修改的文件: src/plugins/perception/, src/tests/unit/test_b03.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: 多语 embedding 候选检索+局部/全局与时序，使用同一 Observation；只读 context。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；只读 Core、fixture 独立测试、增强默认关闭，不改其他成员路径。不得阻塞 M4。
- 输入与输出: final+context→candidates/score。
- 异常处理: 模型超时回 lexical；低分不确认。
- 测试命令: `python -m pytest src/tests/unit/test_b03.py -q`；`python src/scripts/validate_bundle.py`。
- 验收标准: fixtures 契约、真实留出与 baseline 对照，报告准确率/覆盖/延迟。
- 失败后的备选方案: 模型超时回 lexical；低分不确认；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: 语义 provider、评估；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: B04, B05, B06, B08。

### [ ] B04 · 身份融合与时序稳定 （可选）
- Task ID: B04
- Owner: B
- Priority: P1
- Stage: M5
- Status: BLOCKED
- Dependencies: B02,B03
- Objective: 提高自动交接准确性。
- 必读文档: AGENTS.md；docs/MVP.md；docs/BUSINESS_LOGIC.md；docs/CONTRACTS.md；docs/TESTING.md; product/README.md 对应功能。
- 允许修改的文件: src/plugins/perception/, src/tests/unit/test_b04.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: 融合自我介绍、语义、声纹、页/顺序；unknown、时序阈值，校准权重；不直接换人。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；只读 Core、fixture 独立测试、增强默认关闭，不改其他成员路径。不得阻塞 M4。
- 输入与输出: observations→IdentityObservation。
- 异常处理: 声纹缺失仍基础；证据冲突返回unknown。
- 测试命令: `python -m pytest src/tests/unit/test_b04.py -q`；`python src/scripts/validate_bundle.py`。
- 验收标准: 真实身份/未知/错误切换/延迟对照，不劣化安全。
- 失败后的备选方案: 声纹缺失仍基础；证据冲突返回unknown；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: 增强身份 provider；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: B06, B07。

### [ ] B05 · 论点覆盖与异常增强 （可选）
- Task ID: B05
- Owner: B
- Priority: P1
- Stage: M5
- Status: BLOCKED
- Dependencies: B03
- Objective: 识别同义改写、重复、回讲。
- 必读文档: AGENTS.md；docs/MVP.md；docs/BUSINESS_LOGIC.md；docs/TESTING.md; product/README.md 对应功能。
- 允许修改的文件: src/plugins/perception/, src/tests/unit/test_b05.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: 候选覆盖证据/否定数字校验、语义改写和重复；输出 Observation 由Core提交。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；只读 Core、fixture 独立测试、增强默认关闭，不改其他成员路径。不得阻塞 M4。
- 输入与输出: final+claim→coverage suggestion。
- 异常处理: 冲突不认定；人工确认。
- 测试命令: `python -m pytest src/tests/unit/test_b05.py -q`；`python src/scripts/validate_bundle.py`。
- 验收标准: 否定/数字/跳段零错误固定用例，真实 precision/recall 报告。
- 失败后的备选方案: 冲突不认定；人工确认；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: coverage provider、对照；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: B06, B07, B09。

### [ ] B06 · 消融、基线对照与错误分析 （可选）
- Task ID: B06
- Owner: B
- Priority: P1
- Stage: M5
- Status: BLOCKED
- Dependencies: B01,B02,B03,B04,B05
- Objective: 量化增强真实价值。
- 必读文档: AGENTS.md；docs/MVP.md；docs/TESTING.md；docs/TEAM.md; product/README.md 对应功能。
- 允许修改的文件: src/plugins/perception/, src/tests/unit/test_b06.py, src/tests/fixtures/b/；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: 冻结阈值，比较 baseline/semantic/voice，报告准确率覆盖率延迟误切、错误案例；真实留出。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；只读 Core、fixture 独立测试、增强默认关闭，不改其他成员路径。不得阻塞 M4。
- 输入与输出: 标注+providers→报告。
- 异常处理: 指标不足禁用对应增强，记录失败。
- 测试命令: `python -m pytest src/tests/unit/test_b06.py -q`；`python src/scripts/validate_bundle.py`；按 TESTING 运行真实语音/设备评估，记录实际命令、退出码与证据；自动化不代替实测。
- 验收标准: 可重复真实报告与分母/环境，至少一个增益或诚实说明不采用。
- 失败后的备选方案: 指标不足禁用对应增强，记录失败；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: 评估报告与复现命令；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: B07。

### [ ] B07 · 高级 provider 打包与集成 （可选）
- Task ID: B07
- Owner: B
- Priority: P1
- Stage: M5
- Status: BLOCKED
- Dependencies: A19,B04,B05,B06
- Objective: 可选增强不影响基础。
- 必读文档: AGENTS.md；docs/MVP.md；docs/ARCHITECTURE.md；docs/CONTRACTS.md；docs/TEAM.md; product/README.md 对应功能。
- 允许修改的文件: src/plugins/perception/, src/tests/integration/test_b07.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: ProviderMeta、feature flag、固定接口与超时，提交 A 审核的接线建议（A 改共享 composition root）。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；只读 Core、fixture 独立测试、增强默认关闭，不改其他成员路径。不得阻塞 M4。
- 输入与输出: provider→只读观察/回退。
- 异常处理: 禁用/缺模型/超时回基础。
- 测试命令: `python -m pytest src/tests/integration/test_b07.py -q`；`python src/scripts/validate_bundle.py`。
- 验收标准: 契约、独立运行、集成与禁用测试通过。
- 失败后的备选方案: 禁用/缺模型/超时回基础；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: provider 包、接入说明；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: 阶段验收 / G6（如适用）。

### [ ] B08 · 术语词典与混合语言识别 （可选）
- Task ID: B08
- Owner: B
- Priority: P1
- Stage: M6
- Status: TODO
- Dependencies: B03
- Objective: 改善专业词，不阻塞主干。
- 必读文档: AGENTS.md；docs/MVP.md；docs/EXTENSIONS.md；docs/TESTING.md; product/README.md 对应功能。
- 允许修改的文件: src/plugins/perception/, src/tests/unit/test_b08.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: 词典可选适配、语种分开统计；比较前后 CER/WER。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；只读 Core、fixture 独立测试、增强默认关闭，不改其他成员路径。不得阻塞 M4。
- 输入与输出: 术语+final→候选增强。
- 异常处理: 词典失败回原文。
- 测试命令: `python -m pytest src/tests/unit/test_b08.py -q`；`python src/scripts/validate_bundle.py`。
- 验收标准: 真实术语对照，记录许可、延迟和误差。
- 失败后的备选方案: 词典失败回原文；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: 术语支线；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: 阶段验收 / G6（如适用）。

### [ ] B09 · 重复论点与 AI 复盘 （可选）
- Task ID: B09
- Owner: B
- Priority: P2
- Stage: M6
- Status: TODO
- Dependencies: B05
- Objective: 以证据生成分析建议。
- 必读文档: AGENTS.md；docs/MVP.md；docs/EXTENSIONS.md；docs/BUSINESS_LOGIC.md；docs/DEPLOYMENT.md; product/README.md 对应功能。
- 允许修改的文件: src/plugins/perception/, src/tests/unit/test_b09.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: 重复/覆盖证据、可选授权LLM 复盘，引用时间和claim；不重写计划。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；只读 Core、fixture 独立测试、增强默认关闭，不改其他成员路径。不得阻塞 M4。
- 输入与输出: ReplayBundle→建议。
- 异常处理: 无模型用规则/标限制。
- 测试命令: `python -m pytest src/tests/unit/test_b09.py -q`；`python src/scripts/validate_bundle.py`。
- 验收标准: 证据链接正确，未授权不调用；不造事实。
- 失败后的备选方案: 无模型用规则/标限制；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: 分析支线；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: 阶段验收 / G6（如适用）。


## C · 产品体验及支线

### [x] C01 · 设计系统与 fixtures 预览 （可选）
- Task ID: C01
- Owner: C
- Priority: P1
- Stage: M5
- Status: DONE
- Dependencies: A02
- Objective: 独立构建专业 UI。
- 必读文档: AGENTS.md；docs/MVP.md；docs/UX_SPEC.md；docs/TEAM.md；docs/CONTRACTS.md; product/README.md 对应功能。
- 允许修改的文件: src/apps/web/src/enhanced/, src/plugins/experience/, product/ui/, src/tests/e2e/test_c01.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: 设计 tokens/组件/角色/状态，独立 fixture dev route（无服务器）；模拟横幅；不改基础路由。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；只读 Core、fixture 独立测试、增强默认关闭，不改其他成员路径。不得阻塞 M4。
- 输入与输出: fixture→交互预览。
- 异常处理: 缺数据加载/空/错/离线态。
- 测试命令: `python -m pytest src/tests/e2e/test_c01.py -q`；`python src/scripts/validate_bundle.py`；`npm --prefix src/apps/web run build`（A01 建立；B/C 独立预览用 fixtures 配置）。
- 验收标准: desktop/mobile、键盘/对比、模拟标识；独立运行脚本由 A 审核接入。
- 失败后的备选方案: 缺数据加载/空/错/离线态；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: 设计系统、fixtures UI；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: C02, C03。

### [ ] C02 · 专业主持台与成员端 （可选）
- Task ID: C02
- Owner: C
- Priority: P1
- Stage: M5
- Status: IN_PROGRESS
- Dependencies: A02,C01
- Objective: 把算法转化为低干扰体验。
- 必读文档: AGENTS.md；docs/MVP.md；docs/UX_SPEC.md；docs/CONTRACTS.md; product/README.md 对应功能。
- 允许修改的文件: src/apps/web/src/enhanced/, product/ui/, src/tests/e2e/test_c02.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: 专业布局、时间/进度/单提示、提案差异和操作、角色 selectors/commands；独立 fixture 预览。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；只读 Core、fixture 独立测试、增强默认关闭，不改其他成员路径。不得阻塞 M4。
- 输入与输出: role DTO→UI/commands。
- 异常处理: 离线/低置信/过期禁用操作。
- 测试命令: `python -m pytest src/tests/e2e/test_c02.py -q`；`python src/scripts/validate_bundle.py`；`npm --prefix src/apps/web run build`（A01 建立；B/C 独立预览用 fixtures 配置）。
- 验收标准: 交互 fixture 与角色测试，关增强基础可用。
- 失败后的备选方案: 离线/低置信/过期禁用操作；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: 主持/成员增强组件；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: C13。

### [ ] C03 · Replay Studio 多轨时间轴 （可选）
- Task ID: C03
- Owner: C
- Priority: P1
- Stage: M5
- Status: IN_PROGRESS
- Dependencies: A02,C01
- Objective: 可操作复盘工作站。
- 必读文档: AGENTS.md；docs/MVP.md；docs/BUSINESS_LOGIC.md；docs/UX_SPEC.md；docs/CONTRACTS.md; product/README.md 对应功能。
- 允许修改的文件: src/apps/web/src/enhanced/, src/plugins/experience/, src/tests/e2e/test_c03.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: 事件轨/成员/转录/页/ETA/干预，缩放拖动定位证据；可选音频波形，缺音轨标示。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；只读 Core、fixture 独立测试、增强默认关闭，不改其他成员路径。不得阻塞 M4。
- 输入与输出: ReplayBundle→交互时间轴。
- 异常处理: 无媒体/缺口仍显示事件。
- 测试命令: `python -m pytest src/tests/e2e/test_c03.py -q`；`python src/scripts/validate_bundle.py`；`npm --prefix src/apps/web run build`（A01 建立；B/C 独立预览用 fixtures 配置）。
- 验收标准: fixture 时间轴可定位，真实日志接入后可回放；模拟标示。
- 失败后的备选方案: 无媒体/缺口仍显示事件；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: 多轨复盘组件；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: C04, C06, C11.2, C13。

### [ ] C04 · 排练比较与讲稿 Diff （可选）
- Task ID: C04
- Owner: C
- Priority: P1
- Stage: M5
- Status: TODO
- Dependencies: C03
- Objective: 多轮改进可追溯。
- 必读文档: AGENTS.md；docs/MVP.md；docs/BUSINESS_LOGIC.md；docs/UX_SPEC.md; product/README.md 对应功能。
- 允许修改的文件: src/apps/web/src/enhanced/, src/plugins/experience/, src/tests/e2e/test_c04.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: 按 claim ID/显式映射对齐两次会话，比较时间/漏讲/重复；差异跳证据。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；只读 Core、fixture 独立测试、增强默认关闭，不改其他成员路径。不得阻塞 M4。
- 输入与输出: 两 ReplayBundle→comparison。
- 异常处理: revision 不可映射显示 unknown。
- 测试命令: `python -m pytest src/tests/e2e/test_c04.py -q`；`python src/scripts/validate_bundle.py`；`npm --prefix src/apps/web run build`（A01 建立；B/C 独立预览用 fixtures 配置）。
- 验收标准: 跨版本/缺音轨/差异用例；无虚假对比。
- 失败后的备选方案: revision 不可映射显示 unknown；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: 排练对比 UI；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: 阶段验收 / G6（如适用）。

### [ ] C05 · Q&A Arena 模拟答辩 （可选）
- Task ID: C05
- Owner: C
- Priority: P1
- Stage: M6
- Status: TODO
- Dependencies: A02
- Objective: 独立训练支线。
- 必读文档: AGENTS.md；docs/MVP.md；docs/EXTENSIONS.md；docs/DEPLOYMENT.md; product/README.md 对应功能。
- 允许修改的文件: src/plugins/experience/, src/apps/web/src/enhanced/, src/tests/e2e/test_c05.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: 独立问答状态机，材料证据、分配、计时、追问；LLM 可选/人工题 fallback；正式禁代答。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；只读 Core、fixture 独立测试、增强默认关闭，不改其他成员路径。不得阻塞 M4。
- 输入与输出: plan/问题→练习事件/报告。
- 异常处理: 无授权不调用模型；无据标记。
- 测试命令: `python -m pytest src/tests/e2e/test_c05.py -q`；`python src/scripts/validate_bundle.py`；`npm --prefix src/apps/web run build`（A01 建立；B/C 独立预览用 fixtures 配置）。
- 验收标准: fixture 可演示；真实功能可用，问题来源和正式权限验证。
- 失败后的备选方案: 无授权不调用模型；无据标记；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: 答辩练习模块；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: 阶段验收 / G6（如适用）。

### [ ] C06 · Rehearsal Lab 压力测试 （可选）
- Task ID: C06
- Owner: C
- Priority: P1
- Stage: M6
- Status: TODO
- Dependencies: A02,C03
- Objective: 模拟真实意外并复盘。
- 必读文档: AGENTS.md；docs/MVP.md；docs/EXTENSIONS.md；docs/TESTING.md; product/README.md 对应功能。
- 允许修改的文件: src/plugins/experience/, src/apps/web/src/enhanced/, src/tests/e2e/test_c06.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: 独立 simulation session，注入超时/换序/断线/漏页，复用 replay/调度公开接口。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；只读 Core、fixture 独立测试、增强默认关闭，不改其他成员路径。不得阻塞 M4。
- 输入与输出: 模拟事件→模拟复盘。
- 异常处理: 隔离真实日志；失效仅支线。
- 测试命令: `python -m pytest src/tests/e2e/test_c06.py -q`；`python src/scripts/validate_bundle.py`；`npm --prefix src/apps/web run build`（A01 建立；B/C 独立预览用 fixtures 配置）。
- 验收标准: 相同输入可重放；持续模拟标识；真实房间不改。
- 失败后的备选方案: 隔离真实日志；失效仅支线；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: 压力测试模块；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: 阶段验收 / G6（如适用）。

### [ ] C07 · Audience Signal （可选）
- Task ID: C07
- Owner: C
- Priority: P1
- Stage: M6
- Status: TODO
- Dependencies: A02
- Objective: 真实观众互动。
- 必读文档: AGENTS.md；docs/MVP.md；docs/EXTENSIONS.md；docs/CONTRACTS.md；docs/UX_SPEC.md; product/README.md 对应功能。
- 允许修改的文件: src/plugins/experience/, src/apps/web/src/enhanced/, src/tests/e2e/test_c07.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: 公开 join、反馈绑定页/时间，限速去重；后台聚合，不打断正式演讲。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；只读 Core、fixture 独立测试、增强默认关闭，不改其他成员路径。不得阻塞 M4。
- 输入与输出: PublicView/反馈→自有事件。
- 异常处理: 离线不补旧页；无权限拒绝。
- 测试命令: `python -m pytest src/tests/e2e/test_c07.py -q`；`python src/scripts/validate_bundle.py`；`npm --prefix src/apps/web run build`（A01 建立；B/C 独立预览用 fixtures 配置）。
- 验收标准: 观众端越权测试、反馈回放定位。
- 失败后的备选方案: 离线不补旧页；无权限拒绝；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: 观众互动模块；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: 阶段验收 / G6（如适用）。

### [ ] C08 · PPT Bridge （可选）
- Task ID: C08
- Owner: C
- Priority: P1
- Stage: M6
- Status: TODO
- Dependencies: A02
- Objective: 实际原生页码联动。
- 必读文档: AGENTS.md；docs/MVP.md；docs/EXTENSIONS.md；docs/CONTRACTS.md; product/README.md 对应功能。
- 允许修改的文件: src/plugins/experience/, src/apps/web/src/enhanced/, src/tests/integration/test_c08.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: 验证实际 PowerPoint 平台，SlideProvider 读取/遥控页码，Core确认；A审批新适配器。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；只读 Core、fixture 独立测试、增强默认关闭，不改其他成员路径。不得阻塞 M4。
- 输入与输出: 真实PPT事件→slide proposal。
- 异常处理: 不支持/断开回手动。
- 测试命令: `python -m pytest src/tests/integration/test_c08.py -q`；`python src/scripts/validate_bundle.py`。
- 验收标准: 至少一真实平台联动，失败回手动，不宣称动画兼容。
- 失败后的备选方案: 不支持/断开回手动；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: PPT adapter；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: 阶段验收 / G6（如适用）。

### [ ] C09 · Live Captions （可选）
- Task ID: C09
- Owner: C
- Priority: P1
- Stage: M6
- Status: TODO
- Dependencies: A02
- Objective: 低延迟原文及可选译文。
- 必读文档: AGENTS.md；docs/MVP.md；docs/EXTENSIONS.md；docs/CONTRACTS.md；docs/DEPLOYMENT.md; product/README.md 对应功能。
- 允许修改的文件: src/plugins/experience/, src/apps/web/src/enhanced/, src/tests/e2e/test_c09.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: 订阅 final，授权公开字幕；译文异步、术语词典，失败不阻塞。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；只读 Core、fixture 独立测试、增强默认关闭，不改其他成员路径。不得阻塞 M4。
- 输入与输出: final→caption event。
- 异常处理: 翻译失败原文仍显示；未授权不公开。
- 测试命令: `python -m pytest src/tests/e2e/test_c09.py -q`；`python src/scripts/validate_bundle.py`；`npm --prefix src/apps/web run build`（A01 建立；B/C 独立预览用 fixtures 配置）。
- 验收标准: 原文/译文延迟与权限；真实语音测试。
- 失败后的备选方案: 翻译失败原文仍显示；未授权不公开；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: 字幕模块；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: 阶段验收 / G6（如适用）。

### [ ] C10 · 异步排练/临时换人支线入口 （可选）
- Task ID: C10
- Owner: C
- Priority: P2
- Stage: M6
- Status: TODO
- Dependencies: A02
- Objective: 明确两种独立能力的边界。
- 必读文档: AGENTS.md；docs/MVP.md；docs/EXTENSIONS.md；docs/CONTRACTS.md; product/README.md 对应功能。
- 允许修改的文件: src/plugins/experience/, src/apps/web/src/enhanced/, src/tests/unit/test_c10.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: 建立独立入口/flag/fixture，分别选择 C10.1 或 .2；不提前造全套基础设施。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；只读 Core、fixture 独立测试、增强默认关闭，不改其他成员路径。不得阻塞 M4。
- 输入与输出: plan/fixture→隔离支线视图。
- 异常处理: 未选支线隐藏，不影响 live。
- 测试命令: `python -m pytest src/tests/unit/test_c10.py -q`；`python src/scripts/validate_bundle.py`。
- 验收标准: 每入口可关，子项不互依赖。
- 失败后的备选方案: 未选支线隐藏，不影响 live；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: 支线注册与范围说明；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: C10.1, C10.2。

### [ ] C10.1 · Async Rehearsal （可选）
- Task ID: C10.1
- Owner: C
- Priority: P2
- Stage: M6
- Status: TODO
- Dependencies: C10
- Objective: 异步录制与虚拟时间线。
- 必读文档: AGENTS.md；docs/MVP.md；docs/EXTENSIONS.md；docs/DEPLOYMENT.md; product/README.md 对应功能。
- 允许修改的文件: src/plugins/experience/, src/apps/web/src/enhanced/, src/tests/e2e/test_c10_1.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: 片段录制/索引、组合顺序和模拟前序延时；标 simulation。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；只读 Core、fixture 独立测试、增强默认关闭，不改其他成员路径。不得阻塞 M4。
- 输入与输出: 独立片段→虚拟 replay。
- 异常处理: 缺片段 gap；无授权不录。
- 测试命令: `python -m pytest src/tests/e2e/test_c10_1.py -q`；`python src/scripts/validate_bundle.py`；`npm --prefix src/apps/web run build`（A01 建立；B/C 独立预览用 fixtures 配置）。
- 验收标准: 多成员片段时间映射、明确非同场。
- 失败后的备选方案: 缺片段 gap；无授权不录；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: 异步排练；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: 阶段验收 / G6（如适用）。

### [ ] C10.2 · Team Handoff （可选）
- Task ID: C10.2
- Owner: C
- Priority: P2
- Stage: M6
- Status: TODO
- Dependencies: C10,A14
- Objective: 未来段落改派。
- 必读文档: AGENTS.md；docs/MVP.md；docs/EXTENSIONS.md；docs/CONTRACTS.md；docs/BUSINESS_LOGIC.md; product/README.md 对应功能。
- 允许修改的文件: src/plugins/experience/, src/apps/web/src/enhanced/, src/tests/integration/test_c10_2.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: 提出未来改派与新串场审核，契约变更由A批准；检查依赖、预算与成员同意。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；只读 Core、fixture 独立测试、增强默认关闭，不改其他成员路径。不得阻塞 M4。
- 输入与输出: 缺席+plan→迁移提案。
- 异常处理: 不可行提示主持，历史不变。
- 测试命令: `python -m pytest src/tests/integration/test_c10_2.py -q`；`python src/scripts/validate_bundle.py`。
- 验收标准: 未开始段改派合法，已开始段/未批准拒绝。
- 失败后的备选方案: 不可行提示主持，历史不变；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: 改派支线；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: 阶段验收 / G6（如适用）。

### [ ] C11 · 设备提示/媒体同步支线入口 （可选）
- Task ID: C11
- Owner: C
- Priority: P2
- Stage: M6
- Status: TODO
- Dependencies: A02
- Objective: 划分 CueSink 与 MediaStore。
- 必读文档: AGENTS.md；docs/MVP.md；docs/EXTENSIONS.md；docs/CONTRACTS.md; product/README.md 对应功能。
- 允许修改的文件: src/plugins/experience/, src/apps/web/src/enhanced/, src/tests/unit/test_c11.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: 定义独立配置与预览，任选 C11.1/.2；不引入硬件依赖。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；只读 Core、fixture 独立测试、增强默认关闭，不改其他成员路径。不得阻塞 M4。
- 输入与输出: fixture→隔离入口。
- 异常处理: 缺硬件标 unavailable。
- 测试命令: `python -m pytest src/tests/unit/test_c11.py -q`；`python src/scripts/validate_bundle.py`。
- 验收标准: 独立开关与无依赖运行。
- 失败后的备选方案: 缺硬件标 unavailable；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: 支线入口；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: C11.1, C11.2。

### [ ] C11.1 · Personal Cue （可选）
- Task ID: C11.1
- Owner: C
- Priority: P2
- Stage: M6
- Status: TODO
- Dependencies: C11
- Objective: 可穿戴/横屏/独立提示。
- 必读文档: AGENTS.md；docs/MVP.md；docs/EXTENSIONS.md；docs/UX_SPEC.md; product/README.md 对应功能。
- 允许修改的文件: src/plugins/experience/, src/apps/web/src/enhanced/, src/tests/e2e/test_c11_1.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: CueSink 与权限、10s节流，手机横屏或实际穿戴；不自动确认。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；只读 Core、fixture 独立测试、增强默认关闭，不改其他成员路径。不得阻塞 M4。
- 输入与输出: cue→个人提示。
- 异常处理: 锁屏/授权失败回手机基础。
- 测试命令: `python -m pytest src/tests/e2e/test_c11_1.py -q`；`python src/scripts/validate_bundle.py`；`npm --prefix src/apps/web run build`（A01 建立；B/C 独立预览用 fixtures 配置）。
- 验收标准: 至少一实际终端测试，提示不泄露。
- 失败后的备选方案: 锁屏/授权失败回手机基础；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: 个人提示；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: 阶段验收 / G6（如适用）。

### [ ] C11.2 · Media Sync （可选）
- Task ID: C11.2
- Owner: C
- Priority: P2
- Stage: M6
- Status: TODO
- Dependencies: C11,C03
- Objective: 多媒体同步复盘。
- 必读文档: AGENTS.md；docs/MVP.md；docs/EXTENSIONS.md；docs/DEPLOYMENT.md; product/README.md 对应功能。
- 允许修改的文件: src/plugins/experience/, src/apps/web/src/enhanced/, src/tests/integration/test_c11_2.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: source clock offset、媒体索引、双轨/录屏对齐；许可与录音开关。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；只读 Core、fixture 独立测试、增强默认关闭，不改其他成员路径。不得阻塞 M4。
- 输入与输出: 媒体+时钟→同步轨。
- 异常处理: 丢轨只显示 gap。
- 测试命令: `python -m pytest src/tests/integration/test_c11_2.py -q`；`python src/scripts/validate_bundle.py`。
- 验收标准: 真实两轨对齐验证、删除/缺轨/权限。
- 失败后的备选方案: 丢轨只显示 gap；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: 媒体同步；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: 阶段验收 / G6（如适用）。

### [ ] C12 · 远程参与/导出支线入口 （可选）
- Task ID: C12
- Owner: C
- Priority: P2
- Stage: M6
- Status: TODO
- Dependencies: A02
- Objective: 限定 Hybrid 与 Export 的独立范围。
- 必读文档: AGENTS.md；docs/MVP.md；docs/EXTENSIONS.md；docs/CONTRACTS.md; product/README.md 对应功能。
- 允许修改的文件: src/plugins/experience/, src/apps/web/src/enhanced/, src/tests/unit/test_c12.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: 独立 flag、fixture 与 adapter seam，任选子项。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；只读 Core、fixture 独立测试、增强默认关闭，不改其他成员路径。不得阻塞 M4。
- 输入与输出: fixture→隔离入口。
- 异常处理: 未选隐藏。
- 测试命令: `python -m pytest src/tests/unit/test_c12.py -q`；`python src/scripts/validate_bundle.py`。
- 验收标准: 两路线可独立关闭，无强依赖。
- 失败后的备选方案: 未选隐藏；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: 支线入口；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: C12.1, C12.2。

### [ ] C12.1 · Hybrid Sessions （可选）
- Task ID: C12.1
- Owner: C
- Priority: P2
- Stage: M6
- Status: TODO
- Dependencies: C12,A09
- Objective: 远程音源与时钟。
- 必读文档: AGENTS.md；docs/MVP.md；docs/EXTENSIONS.md；docs/CONTRACTS.md；docs/DEPLOYMENT.md; product/README.md 对应功能。
- 允许修改的文件: src/plugins/experience/, src/apps/web/src/enhanced/, src/tests/integration/test_c12_1.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: 多 source_id、偏差/重复语音处理，真实远程和模拟延迟验证；新协议A审批。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；只读 Core、fixture 独立测试、增强默认关闭，不改其他成员路径。不得阻塞 M4。
- 输入与输出: 独立音源→时间对齐 observations。
- 异常处理: 失败回单源，不伪装识别。
- 测试命令: `python -m pytest src/tests/integration/test_c12_1.py -q`；`python src/scripts/validate_bundle.py`。
- 验收标准: 实际远程测试、迟到/重复/权限。
- 失败后的备选方案: 失败回单源，不伪装识别；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: 混合会话；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: 阶段验收 / G6（如适用）。

### [ ] C12.2 · Export & Connect （可选）
- Task ID: C12.2
- Owner: C
- Priority: P2
- Stage: M6
- Status: TODO
- Dependencies: C12,A18
- Objective: 标准导出和第三方适配。
- 必读文档: AGENTS.md；docs/MVP.md；docs/EXTENSIONS.md；docs/DEPLOYMENT.md; product/README.md 对应功能。
- 允许修改的文件: src/plugins/experience/, src/apps/web/src/enhanced/, src/tests/integration/test_c12_2.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: SRT/VTT/JSON/稿件修订输出；第三方明确授权后连接，不承诺校园API。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；只读 Core、fixture 独立测试、增强默认关闭，不改其他成员路径。不得阻塞 M4。
- 输入与输出: ReplayBundle→导出文件。
- 异常处理: 权限/外部API失败保留本地导出。
- 测试命令: `python -m pytest src/tests/integration/test_c12_2.py -q`；`python src/scripts/validate_bundle.py`。
- 验收标准: 时间戳/脱敏/权限测试，实际格式可打开。
- 失败后的备选方案: 权限/外部API失败保留本地导出；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: 导出 adapter；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: 阶段验收 / G6（如适用）。

### [ ] C13 · 增强界面集成与降级验收 （可选）
- Task ID: C13
- Owner: C
- Priority: P1
- Stage: M5
- Status: TODO
- Dependencies: A19,C02,C03
- Objective: 确保 UI 增强不是硬依赖。
- 必读文档: AGENTS.md；docs/MVP.md；docs/UX_SPEC.md；docs/TEAM.md；docs/EXTENSIONS.md; product/README.md 对应功能。
- 允许修改的文件: src/apps/web/src/enhanced/, src/plugins/experience/, src/tests/e2e/test_c13.py；仅本任务的报告，TODO/PROGRESS 由 A 维护。共享契约/根配置变更须 A 审核。
- 实现要求: 独立组件/route 接公开DTO，A审批基础路由接线；测试禁用/错误回基础；只检查所选功能。
- 设计约束: 遵守 CONTRACTS 的类型/权限和 FAILURE_POLICY；只读 Core、fixture 独立测试、增强默认关闭，不改其他成员路径。不得阻塞 M4。
- 输入与输出: fixture+真实DTO→增强UI。
- 异常处理: 失败关闭flag。
- 测试命令: `python -m pytest src/tests/e2e/test_c13.py -q`；`python src/scripts/validate_bundle.py`；`npm --prefix src/apps/web run build`（A01 建立；B/C 独立预览用 fixtures 配置）。
- 验收标准: 基础M4仍通过，增强真实接入与fallback。
- 失败后的备选方案: 失败关闭flag；按 docs/FAILURE_POLICY.md 复现/分类/最小修复；仍不满足验收标 BLOCKED，不勾选。
- 交付物: 集成测试和接线说明；测试代码、命令退出码、报告/证据路径，PROGRESS 记录。
- 后续关联任务: 阶段验收 / G6（如适用）。

## 集成与发布门槛（不计任务数）
- [ ] G1 契约/fixture 冻结，A02 实际通过。
- [ ] G2 A21：关闭所有 B/C；真实分工稿、真实 ASR、至少两物理设备、四终端、合法压缩/确认/复盘；M4 指标达标。
- [ ] G3 仅已选增强契约/真实集成/禁用回退；未选注明 N/A。
- [ ] G4 正常/故意超时/跳段回讲/临时交接/过期/断线/ASR 降级真实与注入证据。
- [ ] G5 必讲保护、角色/投影、录音同意与删除、低干扰交互。
- [ ] G6 三 README、公开仓库结构、实际部署命令、许可/秘密扫描、真实演示/备用、README 标明限制；公开发布需授权。

## 新 Agent 启动指令
先读 AGENTS.md，检查 git / TODO / PROGRESS / DECISIONS。进入自主推进模式，目标 M0–M4。依据真实依赖领取任务、实施、运行测试并验收，通过才 DONE。普通问题自行排错，允许的降级必须明确标识；没有新证据的重复失败则 BLOCKED 并继续其他就绪任务。保持 A 独立闭环、共享契约、真实数据验证与可扩展性。不要为了支线或视觉优化阻塞 MVP，不要伪造结果。授权、费用、不可逆或核心冲突才请求人工。最终依据 README 从干净 clone 验证，三 README 满足比赛提交要求。
