# Rehearsal GitHub 工作流

GitHub Issues 管理跨成员的任务状态、领取、验收和关闭。 [TODO.md](../TODO.md) 保留编号、依赖、所有权、实施细节及验收标准，由 A 维护。导入前，TODO 的状态和清单是候选数据。导入后，TODO 状态只记录 A 核对后的快照， [PROGRESS.md](../PROGRESS.md) 继续保留时间、结果和交接证据。

## 领取与交付

1. 用 Owner 和 Stage 标签筛任务，再核对依赖 Issue 的实际验收。A 优先推进 M0–M4。B/C 可以在 A02 后独立使用 fixtures，最终集成仍遵循对应依赖与阶段门槛。需要并行处理同一文件时由 A 安排先后顺序。
2. 在 Issue 提出领取，注明角色、依赖和工作范围。A 统一核对当前负责人，并设置唯一 assignee 和 `status:in-progress`，然后留言确认。两人同时申请时由 A 指定一人。子 Agent 使用父任务经 A 分配的工作切片。
3. 从最新 `main` 创建任务分支或独立 worktree，例如 `feat/A01-bootstrap`、`feat/B03-semantic-alignment`、`feat/C03-replay-studio` 或 `fix/A10-alignment-regression`。记录基准 SHA 及契约版本。
4. 实现并运行任务命令、回归和相应的回退验证。每个原子提交记录任务 ID。测试报告标明测试命令、退出码、环境、合成或真实性质以及脱敏证据。
5. 开 PR，附验收证据与限制。准备正式审查时将 Issue 标为 `status:review`。部分交付使用 `Refs #编号`。A 对所有验收条件核对通过后，完整交付 PR 使用 `Closes #编号`。
6. A 复核最新提交、审查和 CI 后合并。完整验收记录指向合并 commit，移除活动状态标签，确认 Issue 以 completed 关闭；部分交付保留 Issue 并标明下一步。遇阻塞用 `status:blocked`，记录原因、退路和恢复条件。其中 `status:todo` 表示未领取，开放任务仅保留一个活动状态标签。

A 管理共享契约、核心、根配置、基线路由及集成。B/C 的允许路径按 [TEAM.md](TEAM.md) 和正式任务规范核对。需要更改共享模块时在 PR 中交由 A 审核与接线。禁止直接推送未审查的开发代码到 `main`、force push、擅自删分支和重写共享历史。

## 移交后的仓库启动顺序

1. A 确认主开发 Agent 完成移交。清点保留的提交和未提交改动，查明应进入首发的文件、基准 SHA 及各项测试。安全检查须覆盖上传分支可达的整个 Git 历史、拟上传新增文件和 Issue 正文。发现真实凭据或个人数据出现在历史时停止，先处理凭据轮换或取得授权的历史清理，再重新审核。权重、录音、私有材料及本地构建保留在本地，单独核对第三方许可。
2. 先查询 `gh repo view Larryppg/Rehearsal --json visibility,defaultBranchRef,isEmpty,viewerPermission`。仓库存在时比对远程提交和本地基准，按共同祖先决定接入方式。确认不存在后，只有取得名称、可见性、拟上传内容的明确批准才创建远程及上传。按批准设置 `origin`，以保留本地历史的普通推送建立 `main`，核对默认分支。公开性和应用验证分别验收。
3. 首发包含审查过的项目基线与协作配置。此后的变更按 GitHub Flow 提交，CI 和另一位写权限成员审查通过后由 A 合并。核验根、`src/`、`product/` 三个 README 及 PRD。项目许可证由团队另行授权。
4. 授权后邀请 B/C，接收邀请后校对权限和 CODEOWNERS。A 管理初始导入，避免同时用脚本或 UI 建立同一批任务。

## 导入现有任务

```sh
python src/scripts/import_github_issues.py
python src/scripts/import_github_issues.py --preview-dir data/issue-preview
```

两条命令都在本地执行，默认预览不访问 GitHub。第一条打印任务数量及状态，第二条生成逐项 Markdown 草稿。人工审查公开草稿及已验收的历史任务，使用移交后提交中的 TODO 数据。正式导入由 A 在单一工作树执行，避免跨机器同时运行。待远程、首发和任务公开获准后，执行：

```sh
python src/scripts/import_github_issues.py --apply
python src/scripts/import_github_issues.py --verify
```

导入器用标题中的原 ID 和正文任务标记匹配打开与关闭的 Issue，排除 PR，发现重复编号或冲突时退出。它仅建立缺少的标签和任务，保留已有 Issue 的状态、正文和人工分配。导入前已验收并标记为 DONE 的任务在创建后按 completed 关闭。核对 [B 感知模块交接记录](../HANDOFF.md) 的独立验证结果，B01–B07 仍需真实语料、模型或集成验收。若网络中断时 Issue 已创建，重跑会复用编号；若已创建的历史 DONE 项仍开放，由 A 核对证据并补结项，再验证。异常退出残留的 `.issue-import.lock` 由 A 确认无进程后清理。首发包含校验通过的 [ISSUE_MAP.json](ISSUE_MAP.json)。后续映射更新使用独立 PR。

## Projects

Projects 可独立于 Issues 启用。只读核查权限为 `read:project`，管理员创建和编辑需要用户授权 `project`。已获授权时使用：

```sh
gh auth refresh --hostname github.com --scopes project
gh project list --owner Larryppg --format json
```

复用同名看板或在 GitHub Projects 中创建 Rehearsal。链接该仓库，创建 Todo、In Progress、Blocked、In Review、Done 五列，添加 Owner（A/B/C）、Priority（P0–P2）、Stage（M0–M6）单选字段。从 Issue 映射把既有任务加入看板，每项用 Issue 的验收状态和标签填值。启用该仓库的 auto-add 工作流，过滤 `is:issue`。核对 Item closed 和 Pull request merged 工作流。由 `Closes #编号` 关闭已验收任务，部分 PR 合并保持源 Issue 开放。对新看板条目初始列使用 Todo，后续状态以对应 Issue 为准；仅在原生工作流可验证时自动同步。归档或未计划关闭的 Issue 由 A 根据结项原因复核列状态。未启用 Projects 时直接使用 Owner、Priority、Stage 和状态标签筛选。

## main 保护及 Actions 验收

A 在初始 CI 实际运行成功后，为 `main` 要求 PR、至少一位其他写权限成员批准、解决讨论、更新分支并通过实际检查 `Rehearsal tests`。开启新提交后撤销旧批准，规则应用到管理员，关闭 force push 和分支删除。GitHub 检查名以首次真实运行显示为准。

CODEOWNERS 提供路径审查路由。A 审核所有合并，A 自己的 PR 由 B 或 C 审批。若 GitHub 强制 CODEOWNERS 审批会让某路径只有 PR 作者一个所有者，暂由 A 人工落实该路径审查策略，直到配置了可批准的第二位所有者。若计划或权限不支持自动保护，A 在实际启用前记录限制，按同一 PR 审查规则执行。

```sh
gh api repos/Larryppg/Rehearsal/branches/main/protection
gh run list --repo Larryppg/Rehearsal --workflow ci.yml --limit 5
gh run view <run-id> --repo Larryppg/Rehearsal
python src/scripts/import_github_issues.py --verify
```

Actions 安装锁定依赖，检查 Python 依赖，类型检查并构建前端，验证 schema、fixtures 和任务目录，然后运行仓库现有 pytest 与回环浏览器用例。本地或 Actions 的合成与回环结果不充当 M4 真机、真人语音或多人实地验收。
