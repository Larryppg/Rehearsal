# Rehearsal | 实时多人演讲 Copilot

> 工程启动包 V4.0 · 2026-12-07 · 规范与测试夹具已交付，应用代码尚未实现。不得将本仓库当前状态描述为已完成 MVP。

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

## 开发后运行（A01/A21 实现并验证后才能声称可用）
默认 Python 3.11、Node 22 LTS、npm、Git；桌面麦克风、浏览器、普通手机。无需 Unity、专用 GPU 或校园数据。复制 `.env.example` 为 `.env`，本地生成至少 32 字节随机 HOST_SECRET；不要提交。默认本地 ASR，LLM 可选。模型下载、许可证与文件校验由 A09 记录并实现。

目标命令（尚未实现的脚本由 A01/A09/A21 建立，不能伪报已执行）：
```sh
python -m venv .venv
# macOS/Linux: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r src/apps/server/requirements.txt
npm --prefix src/apps/web ci
python src/scripts/setup_models.py
npm --prefix src/apps/web run build
python src/scripts/run.py --host 127.0.0.1 --port 8000
```
打开 http://localhost:8000；主控在本机采音。局域网演示将 `--host` 改为 `0.0.0.0`，其他设备在同一可信 Wi-Fi 使用主机 LAN IP；手机仅作为显示/控制端，无需麦克风。公网必须 HTTPS/WSS、访问控制、持久磁盘，不直接暴露开发端口。详细配置、测试与故障备用见 [DEPLOYMENT](docs/DEPLOYMENT.md)。

## 演示和当前状态
按 [demo.md](product/demo.md) 用真实分工讲稿、真实语音和至少两台设备验证；模拟 fixture 只用于开发/备用，并持续显示 SIMULATION。全部任务初始 TODO。M4 的真实验收通过之前不得宣布 MVP 完成。最终发布前由 A 更新本页的实际运行命令、模型信息、测试证据与真实完成范围。

## 公开仓库
比赛要求（根据用户转述，未独立查看截图原件）：公开 GitHub 仓库、根目录/`src/`/`product/` 三个 README，源码在 `src/`，产品材料在 `product/`。不得公开真实录音、声纹、未经授权讲稿、密钥、私有日志。项目许可证由团队确认后添加，第三方依赖与权重逐一核验。

## Codex 开发（V4.1 补充）
直接使用 [启动指令](docs/CODEX_START.md) 和 [多 Agent 调度规范](docs/CODEX_ORCHESTRATION.md)，无需 Cursor。旧有校验报告只描述原V4校验，V4.1 不代表应用实测。
