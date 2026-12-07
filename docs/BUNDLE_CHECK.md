# 工程启动包交付校验

校验对象：V4.0 工程文档、静态契约与合成测试数据。

## 实际执行结果

`python src/scripts/validate_bundle.py`，退出码 0。

```text
PASS schema: 52 definitions; 4 positive fixture files and 6 negative cases
PASS fixture semantics: budget/claim DAG, sample replay, 3 ETA arithmetic cases; 20 scheduler vectors inventoried (solver not implemented)
PASS TODO: 56 tasks, all 43 original IDs, acyclic, 23 A-only M0–M4 tasks; A21 covers mainline
  stage counts: {'M0': 7, 'M1': 4, 'M2': 5, 'M3': 4, 'M4': 3, 'M5': 17, 'M6': 16}
PASS required files and 25 local Markdown links
PASS documentation bundle validation ONLY. No ASR, application, network, optimizer implementation, or device testing was performed.
```

`python src/scripts/next_task.py --owner A --max-stage M4`：

```text
Owner=A, max-stage=M4, ready=1
  A01 [M0/P0] 初始化仓库、环境与 CI 
Read-only: claim via TODO.md + PROGRESS.md, obey ownership and AGENTS.md.
```

## 未验证事项

未实现应用源码、ASR、优化器、真实网络与多设备运行，未下载模型或验证第三方模型许可证；未创建或发布 GitHub 仓库。比赛目录要求按用户本轮转述执行，未独立核对截图。A01–A21 等全部开发任务仍为 TODO；文档校验不得替代任务测试或真实 MVP 验收。
