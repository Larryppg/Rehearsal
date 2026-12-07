# 技术实现说明
服务入口位于 `apps/server/rehearsal/main.py`，浏览器入口位于 `apps/web/src/main.tsx`。`packages/contracts/schema.json` 与 `tests/fixtures/` 为真实已提供的契约和合成样例。开发进度以 [TODO](../TODO.md) 和 [PROGRESS](../PROGRESS.md) 为准。

默认 React + TypeScript + Vite；FastAPI + Pydantic v2 + Uvicorn（单 worker）；SQLite WAL；WebSocket + HTTP；sherpa-onnx 本地流式中英 ASR；规则基础对齐，B 可用多语 embedding/声纹；可选 OpenAI-compatible 文本 LLM（须授权）。模块化单体，阻塞推理移出事件循环。详细选型见 [ARCHITECTURE](../docs/ARCHITECTURE.md)。

代码按 `apps/web`、`apps/server`、`packages/contracts`、`session-core`、`script-compiler`、`scheduler`、`providers`、`plugins`（可选模块）、`tests`、`scripts` 划分。本地 runner 从明确的仓库根加载 Python 模块，后端依赖锁定在 requirements 文件；共享 TS 类型由 JSON Schema 生成。模块路径和技术决策见 [DECISIONS](../docs/DECISIONS.md)。

API：`POST /api/v1/projects`、计划编译/审核、`POST /api/v1/sessions`、房间加入、`WS /api/v1/sessions/{id}/ws`、音频 WS、复盘导出；详细接口、事件、错误、角色与状态机见 [CONTRACTS](../docs/CONTRACTS.md)。核心算法规范见 [BUSINESS_LOGIC](../docs/BUSINESS_LOGIC.md)。测试命令见 [TESTING](../docs/TESTING.md)。运行、模型许可、环境变量与部署见 [DEPLOYMENT](../docs/DEPLOYMENT.md)。

### 本地测试

安装步骤见 [项目说明](../README.md)。

```sh
python src/scripts/validate_bundle.py
python -m pytest src/tests -q
npm --prefix src/apps/web run build
python -m playwright install chromium
python -m pytest src/tests/e2e/test_startup.py -q
```
