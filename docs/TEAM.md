# 团队、所有权与接力

原则：A 是唯一主干负责人，独立实现 M0–M4 的完整产品；B/C 的输入输出契约先冻结，独立 fixture 开发，不阻塞主线。不按“前端/后端/AI 完全分离”硬依赖拆分。七天背景不做工时或日程排期。

| 角色 | 任务 | 最低独立交付 |
|---|---|---|
| A · Tech Lead | A01–A21、相关子项；架构、Core、基础 ASR/匹配/调度、基础多端、复盘、发布 | 关闭增强，M4 真实多人闭环；自己可运行/测试/集成。A06 等 M5 不阻塞 M4 |
| B · 感知增强 | B01–B09；声纹、语义对齐、身份融合、覆盖、语料与对照 | 独立 provider CLI/test + fixtures、留出报告和 fallback；不负责唯一 ASR |
| C · 体验增强 | C01–C13 及子项；主控/成员、专业复盘、支线 | 独立 fixture 预览与组件/E2E、清晰状态和权限；核心基础 UI 不依赖 C |

## 模式
- A-only：仅 A 主线；B/C TODO 不强求，未选旗标 off；A 可自愿在 M4 后挑增强，先记录任务接管。
- 2 人：A 不变，第二人 B（算法型 B01–B07）或 C（C01–C04/C13）；可选一条支线；另一条路线保持 backlog，不强迫同一人完成两套。
- 3 人：A 主干，B 感知，C 体验；A02 提供契约后 B/C 无需等待主干；最终集成在 A19/A21 后按 flags。

## 所有权
A 独占 `src/packages/contracts/`, `session-core/`, `script-compiler/`, `scheduler/`, `providers/`, `src/apps/server/` 及基础 `src/apps/web/src/base/`、主路由/锁文件/部署。B 独占 `src/plugins/perception/`、`src/tests/*/test_b*.py`、脱敏/合成自有 fixtures。C 独占 `src/apps/web/src/enhanced/`、`src/plugins/experience/`、`product/ui/`、`src/tests/*/test_c*.py`。共享 tests/fixtures 新增有命名空间；修改共享 schema/fixture/配置需 A 审核，不直接覆盖。根 TODO/PROGRESS 可按任务行修改，合并冲突保留双方记录；DECISIONS 由 A 审核。允许修改路径以 TODO 为准。

## 分支与合并
`main` 始终可运行；`feat/A10-base-align` / `feat/B03-semantic` 等任务分支，从已批准 schema commit 分出。Agent 先运行 fixture validate、所属测试；PR 附任务 ID、契约版本、变更路径、真实测试/失败、回退与 flags。A 审核 shared/API/role/DB 迁移；必须基线回归 + 选中插件回退测试通过才合入；不重写他人历史、不强制推送。B/C 不能改变 Core 权限或自行添加全局依赖/付费服务；必要依赖先在自己模块隔离，经 A 同意再锁定。

B 独立目标命令（B01/B07 实现）：`python -m pytest src/tests/unit/test_b01.py -q`、`python src/scripts/evaluate.py --split heldout --provider semantic --dataset private/dataset --report data/reports/semantic.json`。C 独立目标命令（C01 实现）：`npm --prefix src/apps/web run dev:fixtures`、`python -m pytest src/tests/e2e/test_c01.py -q`。A01 建立 app 与 runner；A02 提供 fixture；上述尚未实现，不视为已运行。未提供实际团队技能，按角色不是固定人员。任务移交在 PROGRESS 记录 owner/new owner、commit、测试、阻塞和未完成验收。
