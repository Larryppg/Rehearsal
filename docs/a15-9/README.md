# A15.9 · 2026-12-12

Windows，1a85517 加本地工作区，.venv，Edge 无头，尺寸模拟，未做真人理解度、实体手机或多人实测。以下命令退出 0。

```powershell
npm.cmd --prefix src/apps/web run build
$env:UX_CAPTURE='1'; $env:PYTHONUTF8='1'; .\.venv\Scripts\python.exe -m pytest src/tests/e2e/test_a15_9.py src/tests/e2e/test_a15_4.py src/tests/e2e/test_a15_7.py src/tests/e2e/test_a16_4.py --browser-channel msedge -q --disable-warnings --tb=short
python src/scripts/validate_bundle.py
git diff --check
```

[桌面](result-1280.png) · [手机](result-390.png) · [讲解与回退](../../product/demo.md)

| 类型 | 复验入口和来源 | 结果与限制 |
|---|---|---|
| 预设情景 | [主故事](../a15-7/README.md)、[90 秒版](../../product/roadshow/Rehearsal.html) | 原稿预测 10:40，原计划和新计划均为 10:00。同意后模拟 09:58，拒绝保留原稿。 |
| 合成输入、本地模型 | [第七页](../../product/roadshow/Rehearsal.pptx)、本地合成样音（未随仓库提供）、[对应原稿](../../product/roadshow/script-audio.txt) | 核对既有 data/roadshow-build/trial.json、speech.png 和 data/roadshow-sample/sample.wav。Windows Yaoyao 合成 32.175625 秒，WAV 哈希相同。本地 Zipformer 历史记录有四段，第一句末尾「吗」识别为「嘛」。本轮没有重跑模型。新自习室节选只用于试讲。 |
| 本机双窗口 | [A16.4](../a16-4/README.md) 和 test_a16_3.py | 服务端手动提案、撤回、拒绝及确认生效。无真人语音。 |
| 真实多人 | [验收流程](../../product/demo.md) 和 A21 | 仍待获同意的真人、设备及现场验收。 |

Windows PowerPoint 16.0 只读执行 data/roadshow-build/check.ps1 -Tag lastUX，退出 0。检查每页预览与原生 Notes、Sources。第 1 页模拟标识，第 2 页原稿预测，第 3 页两套预算合计各 600 秒，第 4 页删例保规则，第 5 页 D 末票与拒绝，第 6 页事件与模拟结论，第 7 页单人文件试讲。修正第 4 页断行后另六页渲染哈希未变。最终文件 SHA256 为 60367FFFD190A94004BD1ED411F31F8755AC071E2F65F97885ECAE0077A8D00C。
