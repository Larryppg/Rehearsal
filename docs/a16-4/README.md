# A16.4 · 2026-12-12

Windows，1a85517 加本地工作区，.venv，Edge 无头，尺寸模拟，未做真人理解度、实体手机或多人实测。以下命令退出 0。

```powershell
npm.cmd --prefix src/apps/web run build
$env:UX_CAPTURE='1'; $env:PYTHONUTF8='1'; .\.venv\Scripts\python.exe -m pytest src/tests/e2e/test_a16_4.py src/tests/e2e/test_a16.py src/tests/e2e/test_a16_1.py src/tests/e2e/test_a16_2.py src/tests/e2e/test_a16_3.py src/tests/e2e/test_a17.py --browser-channel msedge -q --disable-warnings --tb=short
python src/scripts/validate_bundle.py
git diff --check
```

[主持 1280×720](host.png) · [成员 390×844](member.png)

TeamBrief、RoomViews、HostActions、teamBrief.css、test_a16_4。旧版缺首屏段首。新路径用本机服务与两个 Edge 上下文，关闭增强，手动改 B 为 130 秒，确认、拒绝按钮完全可见。主持确认再撤回，成员继续原稿。回归包括接受生效、拒绝、断线恢复、过期模拟帧和投影隔离。故障时核对原稿与服务器状态，保留原控制台操作。
