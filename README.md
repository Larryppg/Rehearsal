# Rehearsal | 实时多人演讲 Copilot

> 当前提供服务端启动、浏览器入口和健康检查。里程碑状态见 TODO.md 与 PROGRESS.md。

Rehearsal 将分工讲稿编译成可执行计划，实时识别实际发言、预测时间风险，在不破坏必讲论点的前提下提出压缩讲稿和多人预算调整；演讲结束后以统一时间轴复盘。区别于传统计时器或 PPT 提词器，它用真实内容进度驱动团队决策。适用于课堂 Pre、项目路演、学术汇报与合规答辩。

## 快速入口
- [完整产品 PRD](product/README.md) · [用户流程](product/user-flow.md) · [界面原型](product/prototype/wireframes.md) · [演示脚本](product/demo.md)
- [技术实现说明](src/README.md) · [MVP 里程碑](docs/MVP.md) · [业务规则](docs/BUSINESS_LOGIC.md) · [契约](docs/CONTRACTS.md)
- AI Coding Agent 从 [AGENTS.md](AGENTS.md) 进入；[TODO.md](TODO.md) 为任务状态权威来源（[按阶段的简明索引](docs/TASK_INDEX.md)）；[PROGRESS.md](PROGRESS.md) 为交接日志。

## 立即验证此文档包（现有可运行命令）
需 Python 3.11+；在仓库根目录运行：
```sh
python -m pip install -r src/tests/requirements-contracts.txt
python src/scripts/validate_bundle.py
python src/scripts/next_task.py --owner A --max-stage M4
```
该命令仅校验工程文档包、任务依赖和 JSON fixtures；不代表业务应用、ASR 或部署已完成。

## 本地运行

使用 Python 3.11+ 和 Node 22.12+。在仓库根目录执行：

```sh
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -r src/apps/server/requirements-dev.txt
npm --prefix src/apps/web ci
npm --prefix src/apps/web run build
python src/scripts/run.py --host 127.0.0.1 --port 8000
```

打开 [本地浏览器入口](http://localhost:8000)。健康检查在 `/api/v1/health`。局域网和正式部署约束见 [部署文档](docs/DEPLOYMENT.md)。测试和实机验收进度见 [交接日志](PROGRESS.md)。
## 公开仓库
比赛要求（根据用户转述，未独立查看截图原件）：公开 GitHub 仓库、根目录/`src/`/`product/` 三个 README，源码在 `src/`，产品材料在 `product/`。不得公开真实录音、声纹、未经授权讲稿、密钥、私有日志。项目许可证由团队确认后添加，第三方依赖与权重逐一核验。

## Codex 开发（V4.1 补充）
直接使用 [启动指令](docs/CODEX_START.md) 和 [多 Agent 调度规范](docs/CODEX_ORCHESTRATION.md)，无需 Cursor。旧有校验报告只描述原V4校验，V4.1 不代表应用实测。
