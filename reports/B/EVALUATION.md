# B01–B07 感知验证报告

## `SIMULATION` 留出集结果

2026-12-08 在 Windows 11（AMD64，build 10.0.26300）、Python 3.13.2、CPU 环境运行。9 个合成会话共 81 个窗口，固定种子 `rehearsal-b-v1` 按会话划为开发集 6 场 54 窗和留出集 3 场 27 窗。开发集选出语义相似度 `0.87`、声纹余弦 `0.85`，随后将这组阈值应用于整个留出对照。语义与声纹输入来自预设的测试替身。延迟用时包含 provider 调用与候选校验，范围限于进程内 `observe`，不含 ASR、模型启动、音频读取和 Core 提交。

- **基础词法**。段落候选准确率 6/6，覆盖 6/24（25.0%）。正确身份 16,200/48,600 毫秒（33.3%），身份覆盖 21,600/48,600 毫秒（44.4%）。误切候选 3/27，延迟 P50 1.40 ms、P95 2.10 ms，样本 27。
- **语义增强**。段落候选准确率 17/17，覆盖 17/24（70.8%）。正确身份 27,000/48,600 毫秒（55.6%），身份覆盖 32,400/48,600 毫秒（66.7%）。误切候选 3/27，延迟 P50 2.07 ms、P95 3.01 ms，样本 27。
- **语义与声纹**。段落候选准确率 17/17，覆盖 17/24（70.8%）。正确身份 27,000/48,600 毫秒（55.6%），身份覆盖 27,000/48,600 毫秒（55.6%）。误切候选 0/27，延迟 P50 2.13 ms、P95 2.67 ms，样本 27。

三组未知拒识均为 3/3，误推进均为 0/27。三组 `COVERED` precision 均为 6/6，recall 均为 6/9，mandatory false-positive 为 0。合成的冲突场景使用了声纹与自我介绍不一致的迹象，使三处误切候选转为弃权。释义仅输出待确认候选，是这批合成覆盖的三处召回缺口。 `SIMULATION` 的延迟和准确率仅验证对照流程及固定用例。

### 分母和校准

- 段落准确率以可标注段落中产生定位候选的窗口为分母。覆盖率以全部有段落真值的窗口为分母。脱稿窗口计入误推进统计，任何错误非空定位候选都计一次。
- 身份准确率和覆盖率以人工标注为可评估的活动语音毫秒数为分母。未知计入准确率分母。未知拒识用未知窗口计数。误切分母为输入快照有已确认讲者且身份可评估的窗口，分子为提出和该讲者不同、同时与人工真值不符的非空候选。
- `COVERED` precision/recall 按「窗口 × 论点」计数。`PARTIAL` 和 `UNCERTAIN` 保留人工确认空间。分母为零时输出 `null`。
- 词法、语义、声纹三组运行相同的 B 候选与校验管线，共享同一输入快照。基础模式只开启 B 词法。真实 A 基础链路的比较待 A 接入后执行。
- 语义开发网格 `0.72/0.80/0.87` 最大化正确定位候选数减两倍误推进数。声纹开发网格 `0.65/0.75/0.85` 依次优先减少误切、提高未知拒识、提高正确身份时长。同分选较保守阈值。留出结果只参与报告。

### 复跑命令

在 A02 基准或包含该契约的 A 审查分支中放置包内 B 文件，以装有仓库开发依赖的 Python 从仓库根目录运行。

```powershell
python src/scripts/evaluate.py --dataset src/tests/fixtures/b/simulation --split heldout --provider all --report reports/B/SIMULATION.json
python -m pytest src/tests/unit/test_b01.py src/tests/unit/test_b02.py src/tests/unit/test_b03.py src/tests/unit/test_b04.py src/tests/unit/test_b05.py src/tests/unit/test_b06.py src/tests/integration/test_b07.py -q
python -m pytest src/tests/unit/test_a02.py -q
python src/scripts/validate_bundle.py
```

合成报告、命令退出码和 A 快照回归证据分别见 [SIMULATION.json](SIMULATION.json)、[verification.txt](verification.txt) 和 [a-regression.txt](a-regression.txt)。

## 真实数据复验

真实验收等待参与者明确同意的语料、已审核的本地模型和 A19 正式接线。拟用的 CAM++ 语种及噪声条件需要真实评估。按 A 的测试规范纳入独立的开发会话、包含多人场次的留出会话和同意参与的未注册讲者。语音和标注均留在仓库外的本机私有目录。

- 使用 `src/tests/fixtures/b/annotation.template.jsonl` 作为单条标注示例。私有 `windows.jsonl` 每行描述一个 `final`，包含 `source=REAL`、匿名 `session_id`、独立录音 `recording_id`、相对 `context` 路径、`chunk`、段落和讲者真值、覆盖论点 ID 列表、场景、可选 `wav` 相对路径。`context` 是该 final 提交前的 v1 `AlignmentContext`，`snapshot.source` 也须为 `REAL`。脱稿和未知分别用 `segment_id=null`、`speaker_id=null`。对重叠或不可评估的讲者窗设 `speaker_evaluable=false`。
- 声纹比较用私有 `enrollment.jsonl`。每行填写匿名 `speaker_id`、独立 `recording_id`、相对 `wav` 路径及 `consented=true`。注册段落使用 20–40 秒，探测段使用 1–12 秒。格式为 16 kHz 单声道 PCM16 WAV。注册参考与开发、留出录音须单独录制，换文件名不能复用同一参考。两个人工标注员可抽查时间边界、未知讲者、否定和数字变化。
- 真实评估使用 `--source REAL --approved-local-data` 和仓库外的 `--dataset`。语义使用 `--semantic-model`、`--semantic-sha256`，声纹叠加 `--voice-model`、`--voice-sha256`、`--private-root`。只有 A 核实本机目录权限、语料同意及模型适用许可后才能用这些选项。真实报告记录聚合指标，并另行记录设备、语种、噪声、模型版本及授权范围。

当前验收状态见 [HANDOFF.md](../../HANDOFF.md)。
