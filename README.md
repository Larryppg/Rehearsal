# Rehearsal | 实时多人演讲 Copilot

Rehearsal 支持单人试讲和多人排练。主持人可跟踪讲稿进度，查看超时预测，与队员确认预算调整，并在结束后复盘。

[协作指南](CONTRIBUTING.md) · [团队入门](docs/TEAM_ONBOARDING.md) · [任务列表](https://github.com/Larryppg/Rehearsal/issues) · [测试记录](docs/A_VERIFICATION.md)

## Windows 一键启动

1. 安装 **Python 3.11+** 和 **Node.js 22.12+（含 npm）**，确保终端能找到它们。首次安装项目依赖需要访问 PyPI 和 npm 仓库。
2. 在项目根目录双击 **`START.bat`**，或在 PowerShell 中执行 `.\START.bat`。脚本会准备 Python 虚拟环境和项目依赖，构建前端，并启动 FastAPI。前端和 API 共用一个端口，就绪后会在默认浏览器打开 [Rehearsal 工作台](http://127.0.0.1:8000/)。
3. 在「主持登录」中输入项目根目录 **`.env`** 里的 `HOST_SECRET`，点击「连接工作台」。首次缺少密钥时脚本会在本机生成。如果通过系统环境变量设置了 `HOST_SECRET`，请使用该值。
4. 体验结束后双击 **`STOP.bat`**，或执行 `.\STOP.bat`。它只停止由此目录的启动脚本启动的实例。项目、讲稿和复盘保存在本机，默认数据目录为 `data/`。

如果 **8000 已被占用**，在项目根目录运行 `.\START.bat 8010`，访问 [8010 上的工作台](http://127.0.0.1:8010/)。也可替换为其他空闲端口。希望以后双击就用 8010，可在 `.env` 中设置 `APP_PORT=8010`。可用 `netstat -ano | findstr :8000` 查看占用者 PID。如果当前目录已启动了一个实例，先用 `.\STOP.bat` 停止，再切换端口。启动日志位于 `data/windows-launcher/server.log`。

### 从项目工作台完成一次排练

1. 从顶部进入「项目工作台」，输入项目名称并创建项目。保留默认单人和 300 秒，填「成员 1 姓名」及「讲稿文本 1」。多人排练时可添加成员和段落，并分配每段发言人。各成员目标秒数之和须等于总时长。
2. 点击「保存草稿」，逐段选中完整稿并点击「确认审核」。全部完整稿审核后点击「冻结版本」并确认，选择「排练」，点击「创建房间」。
3. 在「主持控制台」点击「开始演讲」。可手动选择当前发言人和段落，也可暂停、继续。要在同一台电脑上试成员或投影界面，展开「邀请成员或投影」，生成一次性邀请链接，在另一个标签页打开。其他设备访问需按 [局域网部署说明](docs/DEPLOYMENT.md) 配置。
4. 点击「结束演讲」并确认，再打开「查看复盘」查看事件时间轴。历史会话也可从顶部「演讲会话」进入。

手动排练可直接体验。要试本地语音，在项目根目录运行以下命令安装可选依赖和模型，然后重启。取得参与者同意后，在房间内点击「参与者已同意采音」→「开启麦克风」→「启用自动跟稿」。原音保存需要单独勾选同意。

```powershell
.\.venv\Scripts\python.exe -m pip install -r src/apps/server/requirements-asr.txt
.\.venv\Scripts\python.exe src/scripts/setup_models.py
```

> A 主线已接通讲稿工作台、多人房间、本地语音跟稿、调度确认和复盘。真实设备与团队现场量化验收仍待完成。

Rehearsal 将分工讲稿编译成可执行计划，实时识别实际发言、预测时间风险，在不破坏必讲论点的前提下提出压缩讲稿和多人预算调整；演讲结束后以统一时间轴复盘。转录和已确认的讲稿进度会更新团队的完场预测。适用于课堂 Pre、项目路演、学术汇报与合规答辩。

## 快速入口
- [完整产品 PRD](product/README.md) · [用户流程](product/user-flow.md) · [界面原型](product/prototype/wireframes.md) · [演示脚本](product/demo.md)
- [技术实现说明](src/README.md) · [MVP 里程碑](docs/MVP.md) · [业务规则](docs/BUSINESS_LOGIC.md) · [契约](docs/CONTRACTS.md)
- AI Coding Agent 从 [AGENTS.md](AGENTS.md) 进入；[GitHub Issues](https://github.com/Larryppg/Rehearsal/issues) 管理任务状态，[TODO.md](TODO.md) 保留任务规范和依赖（[按阶段的简明索引](docs/TASK_INDEX.md)）；[PROGRESS.md](PROGRESS.md) 为交接日志。

## 主持快速试讲

登录后粘贴讲稿，点击「开始试讲」。页面会显示原稿并开始单人计时，默认预算为 5 分钟。初始状态显示「当前仅计时」。同意并成功开启麦克风后，状态显示「已在听」。点击「结束试讲」并确认后，可查看这次复盘。

也可以在「音频输入」里选择「测试音频文件」上传 WAV 或 MP3，文件最多 50 MB、10 分钟。点击「我同意处理所选音频」和「开始识别文件」，应用按原速用已安装的本地模型识别。无需开麦。识别结束后点「结束试讲」→「查看复盘」→「语音」，文件转录带有「测试音频文件」标识，原音不会保存。

## 立即验证此文档包（现有可运行命令）
需 Python 3.11+；在仓库根目录运行：
```sh
python -m pip install -r src/tests/requirements-contracts.txt
python src/scripts/validate_bundle.py
python src/scripts/next_task.py --owner A --max-stage M4
```
该命令仅校验工程文档包、任务依赖和 JSON fixtures；不代表业务应用、ASR 或部署已完成。

## 手动启动

使用 Python 3.11+ 和 Node 22.12+。先复制 `.env.example` 为 `.env`，将 `HOST_SECRET` 设置为至少 32 字节的本地随机值。可运行 `python -c "import secrets; print(secrets.token_urlsafe(32))"` 生成。主持端用该值登录。Windows PowerShell 可使用 `npm.cmd` 执行下列 npm 命令。

```sh
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -r src/apps/server/requirements.txt
npm --prefix src/apps/web ci
npm --prefix src/apps/web run build
python src/scripts/run.py --host 127.0.0.1 --port 8000
```

打开 [Rehearsal 工作台](http://127.0.0.1:8000/)。如使用其他端口，同步修改命令和访问地址。手动启动的实例在原终端按 Ctrl+C 停止。已有本地语音模型时可按 [完整演示流程](product/demo.md) 体验跟稿和调度。

## 验证与协作基线

[回归和公开录音实测](docs/A_VERIFICATION.md) · [A02 共享契约及基准提交](docs/A02_BASELINE.md) · [任务规范](TODO.md) · [交接日志](PROGRESS.md)

## 公开仓库
比赛要求（根据用户转述，未独立查看截图原件）：公开 GitHub 仓库、根目录/`src/`/`product/` 三个 README，源码在 `src/`，产品材料在 `product/`。不得公开真实录音、声纹、未经授权讲稿、密钥、私有日志。项目许可证由团队确认后添加，第三方依赖与权重逐一核验。

## Codex 开发（V4.1 补充）
直接使用 [启动指令](docs/CODEX_START.md) 和 [多 Agent 调度规范](docs/CODEX_ORCHESTRATION.md)，无需 Cursor。旧有校验报告只描述原V4校验，V4.1 不代表应用实测。
