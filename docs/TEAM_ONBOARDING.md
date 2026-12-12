# Rehearsal 团队入门

A 核心架构、主线实现、集成及验收。[A 的 Issues](https://github.com/Larryppg/Rehearsal/issues?q=is%3Aissue+label%3Aowner%3AA)

B 感知增强、声纹、语义跟稿与算法验证。[B 的 Issues](https://github.com/Larryppg/Rehearsal/issues?q=is%3Aissue+label%3Aowner%3AB)

C 专业界面、复盘工作站和选定支线。[C 的 Issues](https://github.com/Larryppg/Rehearsal/issues?q=is%3Aissue+label%3Aowner%3AC)

## 加入与启动

1. 把 GitHub 用户名发给 A。接受仓库邀请，确认具备分支推送及 PR 审查权限。A 在权限生效后绑定对应 CODEOWNERS 路径。
2. 克隆仓库并配置本地环境，参见 [根 README](../README.md) 和 [实现说明](../src/README.md)。Windows 运行 START.bat 可以自动生成本机配置，手动启动时按 README 设置环境变量。
3. 在任务入口检查依赖 Issue 的验收或关闭记录。向 A 申请领取；A 指定唯一负责人后，从 `main` 开出任务分支，例如 `git switch -c feat/B03-semantic-alignment`。
4. 读 [团队所有权](TEAM.md)、[契约](CONTRACTS.md) 及 [任务细节](../TODO.md)。本地运行任务指定测试和应用回归，在 PR 中记录准确结果。
5. 同步和合并流程见 [GitHub 工作流](GITHUB_WORKFLOW.md)。

```sh
git clone https://github.com/Larryppg/Rehearsal.git
cd Rehearsal
git switch main
git pull --ff-only
```

## 迁移已有独立开发包

1. 保留完整原包及正在开发的目录。记录包的基准提交、wire 版本、schema 哈希、已完成任务和测试证据。
2. 核对主仓 [A02 基准](CONTRACTS.md) 与当前 `main` schema。原交接基准为 `95c65327a24df173d6b7f792b2fa611e0ad8ebf7`、wire `1.0.0`。用 `git diff <交接基准>..main -- src/packages/contracts` 对比现行差异。
3. 从主仓 `main` 为每项任务建分支，逐项迁移本角色的源码、测试和必要文档。若原包有 Git 提交，先检查 `git show --stat <提交>`。仅当整个提交都在允许范围内且证据完整时，才把它引入任务分支；其他情况按文件或补丁迁移。
4. 按任务的允许路径核对文件清单和依赖差异。共享 schema、基线 fixtures、根配置、锁文件、AGENTS、TODO 和 PROGRESS 的变更需求交给 A。仅迁移合成或可公开的脱敏 fixtures。
5. 把缺少的接线或依赖列在 PR 中，由 A 单独审查与实现。执行测试和禁用增强的回退检查后推送任务分支，开独立 PR，并关联对应 Issue。
