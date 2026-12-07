# A02 共享契约基线

- Wire 版本 `1.0.0`
- Git 基准 `95c65327a24df173d6b7f792b2fa611e0ad8ebf7`
- `schema.json` 的 SHA-256 为 `833b7c84941866608cfd1c7956f90f50ee1c65493b7702414dbc8c2e4c23071e`（LF）

共享内容包括 [JSON Schema](../src/packages/contracts/schema.json)、[TypeScript 类型](../src/packages/contracts/types.ts)、[Python 校验与接口](../src/packages/contracts/__init__.py)、[协议说明](CONTRACTS.md)和 [fixtures](../src/tests/fixtures/README.md)。B/C 按基准开发，保留本仓库的 schema、原 fixtures 和锁文件。

核对基准时保留 LF。在 Windows 导出时可对归档命令加 `git -c core.autocrlf=false archive`。契约回归命令为 `python -m pytest src/tests/unit/test_a02.py -q` 和 `python src/scripts/validate_bundle.py`。
