# 技术实现说明
服务入口位于 `apps/server/rehearsal/main.py`，浏览器入口位于 `apps/web/src/main.tsx`。`packages/contracts/schema.json` 与 `tests/fixtures/` 为真实已提供的契约和合成样例。[GitHub Issues](https://github.com/Larryppg/Rehearsal/issues) 记录任务状态，[任务规范](../TODO.md) 和 [验证记录](../PROGRESS.md) 保留依赖与验收依据。

默认 React + TypeScript + Vite；FastAPI + Pydantic v2 + Uvicorn（单 worker）；SQLite WAL；WebSocket + HTTP；sherpa-onnx 本地流式中英 ASR；规则基础对齐，B 可用多语 embedding/声纹；可选 OpenAI-compatible 文本 LLM（须授权）。模块化单体，阻塞推理移出事件循环。详细选型见 [ARCHITECTURE](../docs/ARCHITECTURE.md)。

代码按 `apps/web`、`apps/server`、`packages/contracts`、`session-core`、`script-compiler`、`scheduler`、`providers`、`plugins`（可选模块）、`tests`、`scripts` 划分。本地 runner 从明确的仓库根加载 Python 模块，后端依赖锁定在 requirements 文件；共享 TS 类型由 JSON Schema 生成。模块路径和技术决策见 [DECISIONS](../docs/DECISIONS.md)。

API：`POST /api/v1/projects`、计划编译/审核、`POST /api/v1/sessions`、房间加入、`WS /api/v1/sessions/{id}/ws`、音频 WS、复盘导出；详细接口、事件、错误、角色与状态机见 [CONTRACTS](../docs/CONTRACTS.md)。核心算法规范见 [BUSINESS_LOGIC](../docs/BUSINESS_LOGIC.md)。测试命令见 [TESTING](../docs/TESTING.md)。运行、模型许可、环境变量与部署见 [DEPLOYMENT](../docs/DEPLOYMENT.md)。

## 从建房到复盘

1. [工作台](apps/web/src/base/Workbench.tsx) 保存分工讲稿。主持审核稿件并冻结版本，服务端根据该版本创建房间。
2. [会话核心](packages/session-core/rehearsal_core.py) 校验命令、授权与提案。主持和受影响成员分别确认后，服务端提交调整并通过 WebSocket 分发各角色有权查看的状态。
3. [现场路演](apps/web/src/base/Stage.tsx) 通过现有服务端运行，结束后按会话事件复盘。[离线体验台](apps/web/src/director/index.tsx) 在浏览器内模拟，多角色切换不需要登录。本机采音须用户选择，保留录音还需单独勾选。

## 本地测试

从仓库根目录按[部署说明](../README.md#如何部署)准备 Python 虚拟环境和 Node.js，然后执行以下命令。先构建前端，离线测试会读取构建产物。

```sh
python -m pip install -r src/apps/server/requirements-dev.txt
npm --prefix src/apps/web ci
npm --prefix src/apps/web run build
python -m playwright install chromium
python src/scripts/validate_bundle.py
python -m pytest src/tests -q
```
