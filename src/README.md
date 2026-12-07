# 技术实现说明
当前为规范包，尚无业务应用实现。`packages/contracts/schema.json` 与 `tests/fixtures/` 为真实已提供的契约和合成样例。`scripts/validate_bundle.py` 可执行，其余目录按 TODO 创建，不提前搭建空模块。

默认 React + TypeScript + Vite；FastAPI + Pydantic v2 + Uvicorn（单 worker）；SQLite WAL；WebSocket + HTTP；sherpa-onnx 本地流式中英 ASR；规则基础对齐，B 可用多语 embedding/声纹；可选 OpenAI-compatible 文本 LLM（须授权）。模块化单体，阻塞推理移出事件循环。详细选型见 [ARCHITECTURE](../docs/ARCHITECTURE.md)。

代码按 `apps/web`、`apps/server`、`packages/contracts`、`session-core`、`script-compiler`、`scheduler`、`providers`、`plugins`（可选模块）、`tests`、`scripts` 划分。Python packages 由 server 的 `pyproject.toml` 安装时映射到独立 Python 模块，避免路径魔法；TS 类型从 JSON Schema 生成或手写并做契约测试。A01 确定可复现安装方式，锁定依赖。任何包名/路径调整记录 DECISIONS，不改变职责。

API：`POST /api/v1/projects`、计划编译/审核、`POST /api/v1/sessions`、房间加入、`WS /api/v1/sessions/{id}/ws`、音频 WS、复盘导出；详细接口、事件、错误、角色与状态机见 [CONTRACTS](../docs/CONTRACTS.md)。核心算法规范见 [BUSINESS_LOGIC](../docs/BUSINESS_LOGIC.md)。测试命令见 [TESTING](../docs/TESTING.md)。运行、模型许可、环境变量与部署见 [DEPLOYMENT](../docs/DEPLOYMENT.md)。

### 已可执行
```sh
python -m pip install -r src/tests/requirements-contracts.txt
python src/scripts/validate_bundle.py
```
此为文档/fixture 校验，不是应用测试。A01 需实现实际单测/集成/E2E 脚本和 CI，A21 更新本页并列真实证据。禁止将缺失命令称为已通过。
