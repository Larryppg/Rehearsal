# Rehearsal · 多人演讲的实时调度台

[如何部署](#如何部署) · [代码与实现说明](src/README.md) · [产品需求文档](product/README.md) · [用户流程图](product/user-flow.md) · [原型与运行截图](product/ui/README.md)

**一个人操作全场**　直接打开或发送 [多角色体验台 HTML](product/director/Rehearsal.html)，也可以在已部署服务访问 `/director.html`。免登录分享版在浏览器中独立模拟。需用真实服务器时，主持工作台 → 现场路演 → 审核并进入总控。用顶部席位切换视角，用发言人控件交接麦克风。[两种体验、录音选项和验证说明](docs/a15-11/README.md)

**现场互动路演 · 借你 15 秒，可以吗？** 双击 [START.bat](START.bat)，进入主持工作台选「现场路演」。请评委用独立讲者窗口决定是否换稿，在投影上翻页，最后从本场事件打开复盘。[两分钟操作指南和真实窗口截图](docs/a15-10/README.md)。默认本机、手动计时，建房会保存项目与历史。

**第一位多讲了 40 秒，最后一位还能讲完结论吗？** Rehearsal 根据发言进度估算全队用时，从审核过的讲稿里找出可缩短的内容。主持和受影响的队友都同意后，大家一起换稿。复盘时可以回到每次决定发生的那一刻。

| 你想体验什么 | 从这里开始 |
| --- | --- |
| **先看 60 秒演示** | 下载 [黑客松四人路演](product/interactive/Rehearsal.html) 后双击打开，点「看 60 秒演示」。自习室预约项目里，B 省掉一个例子，D 决定是否同意。免登录、免开麦、无需外网。 |
| 90 秒看懂一次调整 | 下载 [四人路演 HTML](product/roadshow/Rehearsal.html) 后双击打开。离线模拟中试试最后一人同意或拒绝，观察签到规则和预算。另有 [路演幻灯片](product/roadshow/Rehearsal.pptx)。 |
| 试讲自己的稿子 | Windows 双击 [START.bat](START.bat)，在「快速试讲」粘贴讲稿或点「填入示例」。默认单人 5 分钟，手动计时无需麦克风。 |
| 主持团队排练 | 登录后点「开始团队排练」→「四人样稿」→「保存并核对分工」。自习室案例是 10 分钟预算的节选。连续审核 7 份或只审完整稿，亲自确认定稿后邀请队友。已有项目、论点和版本管理仍从「项目工作台」进入。 |

**验证范围**　已有中英公开录音本地识别与复盘记录。离线案例的 10:40 预测、预计节约 40 秒和 09:58 结局均为模拟。真实多人设备和现场效果仍待 A21 验收。

在黑客松自习室案例里，A 开场多讲了 40 秒。B 省略找座位的例子，保留「预约开始后 10 分钟内未签到，系统会自动释放座位。」C 只演示主流程，D 缩短致谢，讲完一间自习室的试点计划。**10:40 是原稿预测，10:00 是调整后计划，09:58 是同意分支的模拟结果。** [照着现场讲解步骤试一次](product/demo.md)。

<p><img src="docs/a16-4/host.png" width="76%" alt="本机 Edge 主持台，四人示例手动提案及签到规则依赖"> <img src="docs/a16-4/member.png" width="20%" alt="同次测试的成员手机尺寸视图，显示省去的故事和保留的规则"></p>

图为本机 Edge 双窗口测试，使用虚构讲稿，手机尺寸由浏览器模拟。主持手动把 B 的预算从 02:30 调至 02:10，20 秒转为预留。两人确认前仍用原稿。没有采音，也没有测量实际节时。

## 四人路演 · 第一次看

首页和 `/demo` 共用这段模拟。演示第 30 秒看 B 保留的签到规则，42 秒轮到 D 投票。选择「更多 → 我来决定」可以暂停接管。拒绝、撤回或接管后超时都会保留原稿。10:40 是原稿预测，10:00 是调整后计划，09:58 仅为成功分支的模拟结束时间。[桌面与手机截图](docs/a15-7/README.md)

## 自由探索 · 星际旅行

![星际旅行模拟演示，主持和三位讲者已确认，小夏仍用原稿](docs/a15-6/overview.png)

**台上多讲了 40 秒。你愿意删掉下一段的例子吗？**

1. 在首页、快速试讲或离线文件展开「自由探索」，选择「一键体验演示」。看小林把“两颗恒星”说成“两个太阳”，再看他多讲一个例子后，小夏的登场时间如何变化。旁白只用设备上的中文音色，不可用时看字幕。
2. 在第 12 秒暂停，切换主持、台上、候场、幕后、观众和复盘。选择视角会停止自动运镜，点「恢复导览」继续。主持能撤回，只有候场的小夏能投最后一票。「只看 PPT」可全屏翻看公开页。
3. 选「我来处理」从 4/5 开始。点击「模拟同意」或「保留原稿」，再继续播放。导览会提前告知模拟同意，自由操作到期保留原稿。第 22 秒只是交接候选，24 秒才换人。
4. 试试「忘词」「脱稿」或快慢变速。在「更多情景」中可以加词、断线和重连。拖到 25 秒跳段，切到台上补讲，去复盘核对证据。结束后点「回到决策点」对照另一种选择。

全程为 SIMULATION。60 秒是演示节选，10 分钟是整段排练预算。额外停顿、加词、变速、跳段和补讲均会影响模拟结果。幕后为只读概念预览。演示不采音、不创建真实会话。详见[计算说明、截图与离线验收](docs/a15-6/README.md)。

科普案例采用 [NASA 系外行星旅行指南](https://science.nasa.gov/exoplanets/immersive/exoplanet-travel-bureau/) 的选题和 [JPL《Visions of the Future》](https://www.jpl.nasa.gov/galleries/visions-of-the-future/) 的四张海报，配写中文稿。海报由 Joby Harris 创作，Courtesy NASA/JPL-Caltech，按 [JPL 图片使用规则](https://www.jpl.nasa.gov/jpl-image-use-policy/) 署名。NASA、JPL 和 Caltech 未为本项目背书。

本机工作台也可直接访问 `/demo?explore`。修改演示后在仓库根目录运行 `node src/apps/web/standalone/export-demo.mjs`，从同一份界面、讲稿和图片生成离线单文件。

## 如何部署

从本仓库下载完整项目或使用 Git 克隆。保留根目录下的启动脚本、配置示例和整个 `src/` 目录。Windows 可直接用下方脚本，其他平台见[手动启动](#手动启动)。

### Windows 一键启动

1. 安装 **Python 3.11+** 和 **Node.js 22.12+（含 npm）**，确保终端能找到它们。首次安装项目依赖需要访问 PyPI 和 npm 仓库。
2. 在项目根目录双击 **`START.bat`**，或在 PowerShell 中执行 `.\START.bat`。脚本会准备依赖、构建前端并启动本机服务，就绪后用短效一次性链接在默认浏览器直接打开「快速试讲」。粘贴讲稿即可开始。服务已在运行时也可以再次双击。
3. 刷新已登录的标签页可继续使用。点击「退出主持」后，再次双击即可重新进入。手动打开普通网址时，可以用项目根目录 **`.env`** 或系统环境变量里的 `HOST_SECRET` 登录。其他设备继续使用房间邀请链接，局域网模式需按 [部署说明](docs/DEPLOYMENT.md) 手动启动。
4. 体验结束后双击 **`STOP.bat`**，或执行 `.\STOP.bat`。它只停止由此目录的启动脚本启动的实例。项目、讲稿和复盘保存在本机，默认数据目录为 `data/`。

如果 **8000 已被占用**，在项目根目录运行 `.\START.bat 8010`，访问 [8010 上的工作台](http://127.0.0.1:8010/)。也可替换为其他空闲端口。希望以后双击就用 8010，可在 `.env` 中设置 `APP_PORT=8010`。可用 `netstat -ano | findstr :8000` 查看占用者 PID。如果当前目录已启动了一个实例，先用 `.\STOP.bat` 停止，再切换端口。启动日志位于 `data/windows-launcher/server.log`。

### 不用麦克风演示换稿

1. 新建四人示例，保存后逐段审核。除了四份完整稿，至少审核 B 的精简稿。冻结并创建排练房间。
2. 展开「邀请成员或投影」，为「B · 方案」生成一次性邀请，在另一个浏览器窗口加入。主持开始演讲，保持 A 在讲。
3. 主持展开「手动调整预算」，把第 2 段改为精简稿，B 调到 130 秒，提交。B 可核对省去的故事和保留的签到规则。主持端能看到第 3 段依赖这条规则。
4. 在演讲计时的 15 秒内由 B 和主持分别确认。也可让最后一人拒绝，观察原预算和原稿保持不变。结束后从复盘跳到提案或决定。开启 `ENABLE_C_COMPARISON` 时可选择同项目、同来源的另一轮已结束排练。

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

[协作指南](CONTRIBUTING.md) · [团队入门](docs/TEAM_ONBOARDING.md) · [任务列表](https://github.com/Larryppg/Rehearsal/issues) · [测试记录](docs/A_VERIFICATION.md)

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

打包请保留完整 `src/`，包括 `src/tests/fixtures/c/`、`public_view.json` 和 `session_simulation.json`。前端类型检查会读取独立预览用的这些样例。离线路演文件可单独下载。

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
不得公开真实录音、声纹、未经授权讲稿、密钥、私有日志。项目许可证由团队确认后添加，第三方依赖与权重逐一核验。

## Codex 开发（V4.1 补充）
直接使用 [启动指令](docs/CODEX_START.md) 和 [多 Agent 调度规范](docs/CODEX_ORCHESTRATION.md)，无需 Cursor。旧有校验报告只描述原V4校验，V4.1 不代表应用实测。
