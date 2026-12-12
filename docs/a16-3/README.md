# 四人排练验收记录

2026-12-12 · Windows · Node 24.14.0 · Python 3.13.2 · Edge 无头浏览器。基线 1a85517 加本地未提交集成。未使用外部语音服务。

## 操作证据

[主持台 1280×720](host.png) 与 [成员端 390×844](member.png) 来自同次本机浏览器测试。虚构图书馆样稿，真实本地服务、SQLite 和 WebSocket，未采集语音。手动选择精简稿并预留 20 秒，尚未生效。没有测量节时。

1. 空白试讲稿可填，输入后按钮禁用，取消跳转保留文本。新建四人示例并逐一批准 7 份稿件，冻结后建房。
2. B 在手机尺寸窗口核对删去的小林故事和保留的签到规则。B 确认后仍用原稿，主持最后确认才换稿。另一场主持和 B 同意、C 拒绝，服务器快照预算与选稿不变。
3. 另用合成成员消息验证 125% 字号、等待和过期按钮。两轮同版 SIMULATION 排练启用对比开关，首轮显示暂无对照，第二轮可选择同版并核对论点。投影隔离另由 A17 回归。

## 复现与范围

在仓库根目录激活虚拟环境。以下命令在本次工作区退出码均为 0。

~~~powershell
npm.cmd --prefix src/apps/web run build
python -m pytest src/tests/unit src/tests/integration -q --tb=short --disable-warnings
python -m pytest src/tests/e2e --browser-channel msedge -q --tb=short --disable-warnings
python src/scripts/validate_bundle.py
git diff --check
~~~

单元及集成 134 项通过，浏览器 32 项通过。运行单个文件 `src/tests/e2e/test_a16_3.py` 可复测 5 项。仅需刷新上述截图时，先设置 `$env:A16_CAPTURE_SAMPLE='1'`。

并行 A15.5 移动海报后，再按 Git 已跟踪与未忽略新文件清单复制完整 src、离线路演和 README 至 data/a16-3-candidate。使用本机已缓存的锁定依赖执行 `npm.cmd --prefix src/apps/web ci --offline --no-audit --no-fund` 和构建，均退出 0。副本内复测 test_a15_4、test_a15_5、test_a16_3、test_a17 共 12 项通过。主目录和副本构建入口均为 index-BGa0zVF_.js。副本复用本机 Python 环境，未证明首次安装无需联网。

## 交付边界

A16.3 保持 BLOCKED。最初误标完成时任务图检查失败，A16.2、A18 尚未结项。此处仅记录已通过的本地测试。

保留根目录启动脚本、完整前端、增强模块、服务端、测试样例及路演文件。只导出当前 HEAD 会缺少未提交内容。合成音频 SIMULATION.wav 受 *.wav 忽略规则保护，离线 HTML 无需该文件。发布前另核对授权，勿打包 .env、data、私有录音和日志。

尚缺两台物理设备、四终端十分钟现场排练、真实语音、延迟及效果对照。上述浏览器结果不计入 A21 现场门槛。
