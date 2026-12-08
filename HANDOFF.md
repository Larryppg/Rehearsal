# Rehearsal B 感知增强交接

2026-12-08 · 供主仓负责人 A 审查

## 基准与提交

- A02 冻结基准 `95c65327a24df173d6b7f792b2fa611e0ad8ebf7`，契约版本 `1.0.0`。
- `src/packages/contracts/schema.json` SHA-256 为 `833b7c84941866608cfd1c7956f90f50ee1c65493b7702414dbc8c2e4c23071e`。冻结 Git 对象、独立目录和起始 ZIP 内副本一致。
- 交付源码提交 `f310fdce17fe93ea77173d64afdf7d5d5f00f7d2`，本地分支 `codex/b-perception`，独立目录 `Rehearsal-B`。交接和实测报告随后的提交只记录验证证据。
- 主仓兼容性回归使用 A 的已提交快照 `6950f55e61f779fa2cdbd59e99cf7aa220ac90d4`。审查时将包内 B 路径加入 A 的审查分支。

## 交付范围及状态

- `src/plugins/perception/` 提供候选 provider、契约预筛、语义及词法匹配、身份融合、论点覆盖、本地声纹、推理限时和评估逻辑。
- `src/scripts/evaluate.py` 提供可复跑的对照 CLI。`src/tests/fixtures/b/` 提供脱敏标注模板、契约样例和明确标记的合成数据。
- `src/tests/unit/test_b01.py` 至 `test_b06.py`、`src/tests/integration/test_b07.py` 覆盖本地验证。
- `reports/B/` 含合成对照、指标口径和命令证据，`HANDOFF.md` 供 A 接线。

本地验证已完成。下列任务按原验收标准保留 `BLOCKED`。

- **B01** 会话级切分、脱敏模板和 CLI 可复跑。真实语料验收等待经同意的独立会话。
- **B02** 用合成 PCM 和模拟编码器验证自愿注册、拒识、文件删除及并发撤回。实际 CAM++ 模型、独立录制的声纹参考和未注册讲者实测待验。
- **B03** 多语释义、全局恢复、低置信度、词法回退及只读契约通过合成测试。经 A 批准的本地 MiniLM 权重和真实留出对照待验。
- **B04** 交接、自我介绍、证据冲突、未知讲者、过期、手动锁与防误切通过合成测试。真实自动身份准确率、误切和延迟待验。
- **B05** 同义候选、否定、数字、跳段和重复的固定用例通过。相似度只能支持 `PARTIAL`。真实 `COVERED` precision/recall 待验。
- **B06** 同一合成留出集、分母、环境和开发集阈值校准已复跑。真实对照和采用决策等待语料、获准权重和 A 的基线接线。
- **B07** 导入、默认关闭、`ProviderMeta`、缺模型、故障、超时和返回前契约筛查通过。本地 A19 软件回归可执行。A19 正式验收与 Session Core 接线仍由 A 完成。
- **B08/B09** 保留为可选任务。

## Provider 与回退

- 入口 `from src.plugins.perception import Basis, InferenceLane, LocalVoice, PerceptionConfig, PerceptionProvider, VoiceSample, VoiceStore, filter_observations`。
- `PerceptionProvider(config, semantic_encoder=..., voice_service=..., semantic_lane=...)` 的 `observe(final, ctx, basis=..., voice_sample=..., identity_locked=...)` 返回 v1 `Observation[]`。两参数形式只接受 `ctx.recent_chunks` 里同来源最新的同一 final。主仓应传可信运行时 `Basis`。
- `health()` 返回 v1 `ProviderMeta`。Provider ID `b.perception`，版本 `1.0.0`。`PerceptionConfig()` 的 `enabled`、`semantic`、`voice` 默认均为 `False`。关闭时返回空候选，A 继续走现有基础流程。
- 开启后，语义模型缺失、故障、超时或忙时使用 B 的有界词法路径，声纹 unavailable 时保留文本身份路径。已运行的声纹比对拒识时产生未知候选。候选 `reason` 为固定码。
- 默认模型等待预算为 180 ms。每个 `InferenceLane` 同时最多一个推理，无等待队列。超时结果被丢弃，底层调用仍可能运行，完成前同路新请求立即回退。A 应按模型实例复用 lane，并在事件循环和 Core 锁外的有界 worker 调用。遇到持续卡死，由 A 禁用或回收该模型 worker。报告的延迟为 `observe` 耗时。
- A 应传同一来源、epoch、计划和结构版本的近期 final，遇到暂停、音频 gap、手动覆盖或讲话人已改变时清除历史。B 以 10 秒为证据窗口，使用独立 final 防止同一片段被重复计票。覆盖建议仅考虑已确认讲者和当前选中段。跳段可提出跟稿候选，首次进入新段的覆盖须按最新状态重新评估。

## 本地依赖与模型

- B 的词法路径复用冻结仓已有的 `jsonschema` 与 `pydantic`。本地验证使用 Python 3.13.2、`jsonschema==4.26.0`、`pydantic==2.12.5`、`pytest==8.4.2`。源包使用 Python 3.11+ 标准库 API。
- 语义适配器 `src.plugins.perception.models.LocalSemanticEncoder` 使用 `sentence-transformers==5.1.2` 作为待审依赖候选（Apache-2.0）。目标模型为 `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`，参考修订 `e8f8c211226b894fcb81acc59f3b34ba3efd5f42`（Apache-2.0）。A 审核并锁定 CPU `torch`、`transformers` 等传递版本，准备本地模型目录和 `model.safetensors` SHA-256。适配器指定 `local_files_only=True`、关闭远程代码并校验权重。 [依赖版本](https://pypi.org/project/sentence-transformers/5.1.2/) · [模型卡](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2) · [模型修订](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2/commit/e8f8c211226b894fcb81acc59f3b34ba3efd5f42)
- 声纹适配器 `src.plugins.perception.models.LocalSpeakerEncoder` 使用 `sherpa-onnx==2.0.3`（Apache-2.0）和 `numpy==2.5.5`（BSD-3-Clause 等，详见发行元数据）。参考 CAM++ 上游 `iic/speech_campplus_sv_zh-cn_16k-common` v1.0.0（上游模型页标注 Apache-2.0），ONNX 文件 `3dspeaker_speech_campplus_sv_zh-cn_16k-common.onnx` 的参考 SHA-256 为 `e6af4d4c444f3dab01d991bb9b7d5af98eb979e329f6c8880a19d5553561ed25`。A 审核具体权重分发许可并核对哈希。运行时使用 CPU、一个模型线程。本机确认了已安装的模块和 Python API。 [运行库](https://github.com/k2-fsa/sherpa-onnx/releases/tag/v2.0.3) · [NumPy](https://pypi.org/project/numpy/2.5.5/) · [上游模型](https://www.modelscope.cn/models/damo/speech_campplus_sv_zh-cn_16k-common) · [ONNX 文件](https://huggingface.co/csukuangfj/speaker-embedding-models/blob/main/3dspeaker_speech_campplus_sv_zh-cn_16k-common.onnx)
- 两个权重都等待 A 的使用批准和本机部署。交付中的模型结果均来自合成测试替身。适配器使用调用方已准备的本地路径，云端语音和付费 API 保持禁用。

## A 接线步骤

1. 复核 A02 SHA-256，审查上述提交及包内 B 文件。将 `ENABLE_SEMANTIC_ALIGNMENT`、`ENABLE_SPEAKER_EMBEDDING` 经 A 的静态 composition root 映射到 B 配置，初始关闭。在独立 worker 中加载已审核的本地权重，接入私有 `ProviderMeta` 健康状态。
2. 在 Core 已接受 final 的路径捕获同会话 `Basis.capture(ctx, source_id, active_epoch)`。只给 B 只读快照。调度侧限制每路并发和队列，丢弃过时任务。对手动锁定传 `identity_locked=True`。使用按应用模型实例复用的推理 lane。
3. 从会话当前状态、当前音源及 epoch 重建 `current`，用 `filter_observations(items, final, latest_ctx, sent=basis, current=current, providers={PROVIDER_ID})` 做预筛。Core 再核对最终 final 唯一性和时序、当前状态、证据、候选归属及阈值，由 Core 提交。覆盖仍须核对必讲论点和最新光标。将 A 的基础 provider 作为关闭、超时和不可用时的现有接管路径，避免同一 final 被两条路径重复提交。
4. 注册由本人明确同意后通过授权接口调用 `LocalVoice.enroll(member_id, pcm, consented=True)`，参考段为单人、20–40 秒、16 kHz 单声道 PCM16LE。使用仓库外的本机私有目录，Windows 配置仅授权账号可访问的 ACL。按项目或同意作用域隔离 `VoiceStore`，每个作用域使用同一个 store 实例。处理实时探测时校验被处理者已同意声纹匹配，再传 `VoiceSample(basis, chunk_id, pcm, consented=True)`。会话音频授权与声纹处理同意分别检查。交接或多人重叠时省略探测样本。
5. 撤回时由 A 停止该作用域的声纹采样并使待提交任务失效，调用 `withdraw(member_id)` 使本地向量删除。`delete(member_id)` 幂等删除本地引用及其未完成临时文件。B 注册原音只在内存处理。A 负责删除其独立媒体库或备份中经授权保存的源录音。只发布既有私有角色允许的状态，投影与日志排除音频、向量、私人转录、别名和模型路径。
6. 用 A 的基线重跑 A19、接线后的端到端禁用和回退测试，再用经同意的真实开发集校准。冻结阈值后用同一真实留出集比较基础、语义、声纹，按原验收核对误切、覆盖、延迟和隐私边界。

## 复跑证据

- B01–B07 本地检查、A02 单测、冻结 SHA-256、共享 bundle 校验与合成评估命令及退出码见 [verification.txt](reports/B/verification.txt)。
- A10/A11/A19/A20 及 B07 在 A 快照上的回归见 [a-regression.txt](reports/B/a-regression.txt)。
- 留出集的口径、数据格式和阻塞说明见 [EVALUATION.md](reports/B/EVALUATION.md)，机器可读结果见 [SIMULATION.json](reports/B/SIMULATION.json)。
