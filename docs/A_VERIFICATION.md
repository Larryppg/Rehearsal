# A 主线验证记录

2026-12-07，Windows x64，Python 3.13.2，Node 24.14.0，npm 11.9.0。另以 Node 22.23.5 通过前端类型检查。CI 目标为 Python 3.11 / Node 22。

## 自动化与本地运行

- 生产构建、工程包校验、合并回归均通过，最终套件为 76 passed。回归覆盖讲稿录入、引用验证、人工审核与冻结、主持开始/暂停/恢复/结束、SQLite 事务回滚、幂等命令、检查点恢复、角色隔离、十秒断线恢复、公开翻页、原音删除、复盘及脱敏导出。
- 20 个约束求解夹具全部通过。自动压缩及预算确认在标明 SIMULATION 的定时输入下通过，确认前预算和分支不变，主持人与受影响成员确认后一并提交。
- 基础服务可在关闭 B/C、缺少模型时运行。安装默认模型后，语音处理只在明确同意并启动麦克风时发生。

## 公开录音实测

- 中英来源为 AISHELL-1 Apache-2.0 和 LibriSpeech CC BY 4.0 的公开测试样本。选 AISHELL-1 测试集 S0764 的首 10 条和 LibriSpeech test.clean 小样本包的全部 20 条，原始录音、转录、来源及文件哈希只保留在本机忽略目录。无法据此核定权重训练集重叠。 [AISHELL-1 官方说明](https://openslr.org/33/) · [AISHELL-1 样本镜像](https://huggingface.co/datasets/shenyunhang/AISHELL-1/tree/main/data_aishell/wav/test/S0764) · [LibriSpeech 官方说明](https://openslr.org/12/) · [LibriSpeech 样本选集](https://huggingface.co/datasets/sanchit-gandhi/librispeech_asr_dummy)
- 中文 10 段、42.23 秒，10 段均有 final，CER 6/126 = 4.76%，含尾部处理 RTF 0.0958。英文 20 段、164.49 秒，20 段均有 final，WER 40/441 = 9.07%，含尾部处理 RTF 0.0803。离线末尾补静音后的 final 延迟代理指标 P95 分别为 1033.15 ms、1238.21 ms。
- 另用 Chromium 虚拟麦克风按实时速度播放 4 段公开录音，实际通过 AudioWorklet、PCM WebSocket、Sherpa、会话记录和浏览器复盘。得到 2 个中文 final、2 个英文 final，三次运行分别产生 2、1、1 次自动论点覆盖。无丢帧事件，无原始录音保存。测试房间标记 SIMULATION。
- 模型权重固定在 HF 提交 98590b7ed6443e77b714204da2757d75e1a642f4，安装脚本对 4 文件检查长度和 SHA-256。引擎 sherpa-onnx 2.0.3 已在项目原有 Windows 中文路径加载。 [权重与许可](https://huggingface.co/csukuangfj/sherpa-onnx-streaming-zipformer-bilingual-zh-en-2023-02-20) · [引擎许可](https://github.com/k2-fsa/sherpa-onnx/blob/master/LICENSE)

复跑公开录音验证需要已有 16 kHz mono PCM16 WAV 和清单。清单为 JSON 数组，每条记录含语言 zh/en、同目录相对文件路径 file 和文本 reference。报告只保存匿名序号和统计。

```sh
python src/scripts/setup_models.py --verify-only
python src/scripts/benchmark_asr.py --source PUBLIC_RECORDING --manifest data/public-asr/manifest.json --report data/reports/public-asr.json
python src/scripts/check_browser_audio.py --manifest data/public-asr/manifest.json --report data/reports/browser-audio.json
```

## 现场验收待测

按 [TESTING](TESTING.md) 使用经同意的团队讲稿、实际麦克风以及至少两台物理设备。还需四终端连续十分钟的局域网延迟数据、真实交接和超时提案的多人批准、独立预测误差点及留出覆盖与身份指标。公开录音使用文件输入，且离线延迟是代理指标。M4/G2/G4/G5 保持待验收。
