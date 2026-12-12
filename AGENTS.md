# AGENTS.md — 全局开发指令（规范性）

## 目标、模式与阅读顺序
默认 **自主推进**：读现有实现和任务，持续完成当前路线上的就绪任务，普通错误自行修复；不因小任务完成停下来等待指令。指定任务模式（如“执行 A10”）只执行指定任务及必需未完成依赖，不擅自开启支线；遇到他人正在执行的依赖则记录阻塞并转回请求范围。用户明确限定的范围优先。

首次或上下文丢失后按顺序读：本文件 → `README.md` → `product/README.md` → `docs/MVP.md` → `docs/ARCHITECTURE.md` → `docs/BUSINESS_LOGIC.md` → `docs/CONTRACTS.md` 和 `src/packages/contracts/schema.json` → `docs/FAILURE_POLICY.md` → `docs/TESTING.md` → `docs/TEAM.md` → `docs/UX_SPEC.md` → `docs/EXTENSIONS.md`（如做增强）→ `docs/DEPLOYMENT.md` → `docs/DECISIONS.md` → `TODO.md` → `PROGRESS.md` → [GitHub 工作流](docs/GITHUB_WORKFLOW.md) → 任务对应 fixtures 和源码。

优先级：用户最新明确要求/比赛提交要求 > 本文件硬性安全与执行规则 > `product/README.md` 产品范围 > `MVP.md` 阶段门槛 > 机器 schema + `CONTRACTS.md` 协议 > `BUSINESS_LOGIC.md` 决策规则 > 已批准 DECISIONS > TODO 实施说明 > UX/其他建议。若 schema 与业务规范冲突，不擅自选边，先记录并由 A 以契约变更流程统一；个人猜测和原 PDF 不覆盖新版。原文件内容的保留映射见 `docs/DECISIONS.md`。

## 不可违反
- A 独立交付 M4；关闭 B/C 不影响真实语音→跟稿→预测→提案→确认→同步→复盘。M0/M1 手动版不是 MVP 完成。
- 核心状态只能由服务器 Session Core 验证命令/观察后提交。推断非事实；partial 不改光标/覆盖；锁定论点与前置依赖不可被压缩破坏；历史不得重写（隐私删除例外）。
- 模块化单体；静态 provider 选择、接口注入与 feature flags 足够。禁止预建插件商店、微服务、消息队列集群、复杂 DI 容器。
- 隐私、角色权限、合规使用、投影隔离必须从相应功能第一次出现即执行；未许可不得启用云端音频或付费 API。无外部服务时用手动或本地真实能力降级，不伪装成功。
- 只能在测试通过后标 DONE。禁止删除失败测试、伪造结果、以模拟冒充真识别、偷偷降标准或删功能、重写无关代码、提交密钥/真实个人数据。

## 自主决策边界
可自主选择非核心 CSS、组件细节、等价内部数据结构、无新增费用的兼容依赖及在测试范围内调参；记录影响接口/行为的决定。使用默认技术栈；只有 `ARCHITECTURE.md` 的触发条件满足且有证据才提出替换。涉及新付费服务/外传音频、授权或许可证不明、公开发布、不可逆删除、破坏性契约修改、改变产品目标/验收阈值、突破角色权限必须人类授权。A 审核共享模块；A 由人或其指定 Agent 担任。

## 执行循环
1. 确认角色与工作范围，执行 `git status --short`、`git log -5 --oneline`，读 TODO/PROGRESS 并取得 GitHub 最新 Issue 状态。GitHub Issues 管理跨成员状态、领取与验收，A 维护 TODO 的任务规范及状态快照。保留原工作树未提交成果。公开或首次上传须授权。
2. 按所属角色和阶段选择依赖已验收的任务。A 默认先推进主线 P0；B/C 在 A02 fixtures 就绪后可独立开发，最终集成遵循任务依赖。`python src/scripts/next_task.py --id A10` 可查本地规范和依赖快照，领取前复核 Issue。A 串行批准领取并设置唯一 assignee 和 `status:in-progress`。获确认后，从 `main` 创建独立任务分支或 worktree。
3. 读任务规范、共享契约、测试及验收，核对允许修改路径。复现问题或建立失败测试，完成最小实现、测试与异常分支。B/C 的共享契约、核心状态引擎和他人模块变更需求交给 A。
4. 执行任务列出的命令及回归，记录命令、退出码、环境、真实/模拟性质、证据路径。未创建的测试脚本是任务本身的交付物，不能假设通过。
5. 提交前检查 diff 与秘密文件，作原子提交（例如 `feat(A10): ...`）。开关联 Issue 的 PR，提供真实结果与回退条件；正式送审改 `status:review`，等待审查并处理反馈。部分交付使用 `Refs #编号`，完整验收通过后使用 `Closes #编号`。
6. A 核对正式验收、审查和 CI，合并后同步 Issue、TODO 快照与 PROGRESS 证据。遇阻塞，在 Issue 设 `status:blocked` 并记录根因、尝试、退路及恢复条件。按依赖继续就绪任务；没有新证据的同一修复尝试最多两轮，按 FAILURE_POLICY 排错。

## 恢复上下文及终止
从 GitHub Issue 状态、TODO 规范、最近 PROGRESS、DECISIONS、实际 Git diff 和测试报告恢复，不能假定前一 Agent 的自述真实。若任务进行中而原负责人已退出，由 A 确认交接并记录新的唯一负责人，接手者复跑测试。发现新必需工作用子任务 `A10.x` 等，登记依赖、所有权、验收，不能改原 ID 或扩大产品范围。仅当无就绪任务、必须授权/核心决策冲突、或用户明确停止时中断当前路线。MVP 完成须 `A21` 和 M4 门槛真实通过、G2/G4/G5 证据齐全；最终比赛发布还要 G1/G3/G6。没有实际设备/同意录音等条件则 BLOCKED，不以 fixture 替代。

## Codex 委派补充
当用户明确授权多 Agent，按 `docs/CODEX_ORCHESTRATION.md` 执行；主 Agent=A，负责领取仲裁、共享状态同步与验收。A 可委派 A 所属工作切片，真人队友的 B/C Issue 由队友领取。B/C 及 A-worker 遵守共享契约和各自路径边界。无真实子 Agent能力则串行。启动提示见 `docs/CODEX_START.md`。本补充不改变原M4真实语音门槛、43 个原始编号和已登记子任务。
