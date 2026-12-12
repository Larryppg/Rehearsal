# A15.8 · 2026-12-12

Windows，1a85517 加本地工作区，.venv，Edge 无头，尺寸模拟，未做真人理解度、实体手机或多人实测。以下命令退出 0。

```powershell
npm.cmd --prefix src/apps/web run build
$env:UX_CAPTURE='1'; $env:PYTHONUTF8='1'; .\.venv\Scripts\python.exe -m pytest src/tests/e2e/test_a15_8.py src/tests/e2e/test_a15.py src/tests/e2e/test_a15_2.py src/tests/e2e/test_a16.py src/tests/e2e/test_a16_3.py --browser-channel msedge -q --disable-warnings --tb=short
python src/scripts/validate_bundle.py
git diff --check
```

[桌面核稿](review.png) · [手机空白稿](mobile.png) · [原工作台](../a16-3/README.md)

main、QuickRehearsal、Workbench、Setup 和 test_a15_8。登录后 3 次点击到第一稿，依次点团队排练、四人样稿、保存并核对分工。旧流程需选择段落和稿件，新流程连续点 7 次确认，保留 7 次独立判断，再点定稿并建房并确认。完整稿独练、取消替换、差额、编辑清审、保存 500、建房 503 和服务器成功但回包丢失都已覆盖。重试查回同一房间。未开启录音。失败回项目工作台。
