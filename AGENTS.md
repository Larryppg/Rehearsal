# AGENTS.md — 全局开发指令（规范性）

## 目标、模式与阅读顺序
默认 **自主推进**：读现有实现和任务，持续完成当前路线上的就绪任务，普通错误自行修复；不因小任务完成停下来等待指令。指定任务模式（如“执行 A10”）只执行指定任务及必需未完成依赖，不擅自开启支线；遇到他人正在执行的依赖则记录阻塞并转回请求范围。用户明确限定的范围优先。

首次或上下文丢失后按顺序读：本文件 → `README.md` → `product/README.md` → `docs/MVP.md` → `docs/ARCHITECTURE.md` → `docs/BUSINESS_LOGIC.md` → `docs/CONTRACTS.md` 和 `src/packages/contracts/schema.json` → `docs/FAILURE_POLICY.md` → `docs/TESTING.md` → `docs/TEAM.md` → `docs/UX_SPEC.md` → `docs/EXTENSIONS.md`（如做增强）→ `docs/DEPLOYMENT.md` → `docs/DECISIONS.md` → `TODO.md` → `PROGRESS.md` → 任务对应 fixtures 和源码。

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
1. `git status --short`、`git log -5 --oneline`、读 TODO/PROGRESS；保留用户未提交修改。空仓库仅在确认路径后初始化。不要自动推送或公开仓库。
2. 根据指定角色（缺省 A）和阶段，选择全部依赖 DONE 的最早主线 P0；可用 `python src/scripts/next_task.py --owner A --max-stage M4` 查看就绪任务，或 `python src/scripts/next_task.py --id A10` 查看任务正文及依赖状态。工具只读，不代替任务领取/验收；B/C 只需 A02 fixtures 就绪可并行；未分配角色任务保留 TODO。原子领取任务，改 `IN_PROGRESS`，写 PROGRESS 记录；多人用分支避免争用。
3. 检查允许修改的路径；先复现/建立失败测试，最小实现，补单元/契约/集成测试与异常分支；不能只写空壳。
4. 执行任务列出的命令及回归，记录命令、退出码、环境、真实/模拟性质、证据路径。未创建的测试脚本是任务本身的交付物，不能假设通过。
5. 验收全部达标后标 DONE；否则 BLOCKED 并写根因、尝试、回退和所需帮助；若可恢复仍保持 IN_PROGRESS。更新 PROGRESS、必要 DECISIONS 与 README 的真实状态。
6. 检查 diff 和秘密文件；本地提交（若仓库授权允许）`feat(A10): ...`；B/C PR 只改所属模块。按依赖继续，不受阻任务可继续。没有新证据的同一修复尝试最多两轮，按 FAILURE_POLICY 排错。

## 恢复上下文及终止
从 TODO 状态、最近 PROGRESS、DECISIONS、实际 Git diff 和测试报告恢复，不能假定前一 Agent 的自述真实。若任务 IN_PROGRESS 但执行者退出，明确接手并复跑测试。发现新必需工作用子任务 `A10.x` 等，登记依赖、所有权、验收，不能改原 ID 或扩大产品范围。仅当无就绪任务、必须授权/核心决策冲突、或用户明确停止时中断当前路线。MVP 完成须 `A21` 和 M4 门槛真实通过、G2/G4/G5 证据齐全；最终比赛发布还要 G1/G3/G6。没有实际设备/同意录音等条件则 BLOCKED，不以 fixture 替代。

## Codex 委派补充
当用户明确授权多 Agent，按 `docs/CODEX_ORCHESTRATION.md` 执行；主 Agent=A、唯一全局状态写入者、负责验收。B/C及A-worker不得越界修改共享契约。无真实子 Agent能力则串行。启动提示见 `docs/CODEX_START.md`。本补充不改变原M4真实语音门槛、43原编号及56任务。
