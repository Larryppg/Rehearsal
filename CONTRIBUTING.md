# 贡献指南

开始前读 [团队入门](docs/TEAM_ONBOARDING.md)、[GitHub 工作流](docs/GITHUB_WORKFLOW.md) 和 [AGENTS.md](AGENTS.md)。现有任务的范围、依赖与验收命令见 [TODO.md](TODO.md)，任务编号与 Issue 的对应关系见 [ISSUE_MAP.json](docs/ISSUE_MAP.json)。

- 先在 Issue 留言申请领取。等 A 确认并分配后，从最新 `main` 创建该任务的独立分支或工作树。提交前核对角色和可修改路径。
- 每次提交对应一个可验证的目标，例如 `feat(B03): implement semantic alignment provider`、`test(B03): add paraphrase alignment cases` 或 `fix(A10): handle stale transcript events`。
- PR 的基准分支用 `main`。完整交付使用 `Closes #编号`，部分交付使用 `Refs #编号`。按模板提供测试、限制和回退细节。
- A 负责验收与最终合并。合并前须有另一位具备写权限的成员审查、通过 CI 并解决审查意见。权限要求、检查及人工回退见工作流。
- 发布前复核 git 历史及完整增量。密钥、本地环境、录音、声纹、个人讲稿、未获授权的素材、模型文件和原始日志留在获准的本地位置。
