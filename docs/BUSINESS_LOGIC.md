# 核心业务逻辑（规范性）
以下为默认可复现规则，所有数值是**初始设计参数**，不是实测值；A 可用开发集校准并记录 DECISIONS，但不能自行降低验收门槛。时间统一整数毫秒、中文 Han 字符和英文单词分别计量。空值/缺证据明确表示未知。Core 是唯一状态写者。下面 11 个模块按统一 12 项格式描述；状态/字段定义详见 CONTRACTS。

## 01 讲稿编译 / Script Compiler（A07/A08，M5 AI 增强）
1. **目标**：从手工分工稿或授权材料生成合法、审核冻结的 PlanRevision。
2. **输入/输出**：成员、语言、总时长、最小/目标预算、有序段落、可选页面/来源；输出草案、验证错误、冻结 revision。
3. **前置**：项目存在；成员 ID 唯一；至少 1 段与成员；总目标预算之和等于总时长。
4. **正常流程**：手工按成员/自然段分段→标记独立 claim（命题而非关键词）→每个 claim 归属一个段→录入依赖、锁定必讲→编写 full 与可选 short/minimal/skip→作者逐段审核→主持冻结。M5 用 LLM 返回同一 schema 的候选，引用页/原稿，不自动发布。
5. **规则**：依赖是 claim DAG，边必须指向计划中更早的 claim（同段按 block 顺序）；每个 variant 的 block 最多绑定一个 claim，一个 claim 最多出现一次；full 包含本段全部 claim，所有批准的 variant 均含本段 mandatory，skip 只能用于无必讲且无未来所选依赖的段（全局检查）。关键数字、限定词、否定与因果由作者审核语义；仅 ID 不证明文本正确。unit counts 由服务器 NFKC 归一化后计数（Han 字符逐字，英文连续字母/数字 token，数字+小数作为一个英文 token；标点不计），语言混合分别保存。审核记录 actor/time，冻结后新修改生成新 revision，不在活跃会话改原稿。
6. **状态**：DRAFT→REVIEW→FROZEN；修改后新草案，受影响 variants 回到 DRAFT；已开始会话绑定 revision。
7. **边界**：缺 PPT 仍可录稿；多成员重复 ID、循环、空 mandatory 文本、预算不合、未知页码均拒绝；单成员 HOST 可独立审核。允许段落无 claim 仅过渡。
8. **异常/降级**：文件解析失败回手工录入；LLM 非法 JSON 校验一次修复，仍失败保留原稿和人工分支。默认无云费用。
9. **伪代码**：`parse_or_manual(); validate_schema(); assert_unique_refs(); validate_dag_and_order(); count_units(); validate_variants(); if all_full_approved and host_freeze: immutable_save()`。
10. **测试**：合法 2/4 人稿；引用缺失/循环/mandatory 删除/错误单位；重编译不改旧版；LLM 错误回退。
11. **完成标准**：冻结计划可创建会话；非法计划全部拒绝；审核记录和旧版可追踪；无外部 API 也可完成。
12. **扩展**：`compile(input)->DraftPlan`、`validate(plan)->errors`、`SlideProvider`/LLM adapter；PPT、协同改稿不改变冻结语义。

## 02 音频采集（A09/A20）
1. **目标**：单主持电脑连续采音，时钟可追踪，普通设备即可。
2. **输入/输出**：getUserMedia stream；AudioWorklet/downmix/resample 输出 mono PCM signed int16 little-endian 16kHz，20ms/frame、5 帧聚合 100ms/3200 bytes；音频 WS 包含源 ID/epoch/seq/采样偏移。
3. **前置**：HOST 持音频权限、参与者同意、localhost/HTTPS，开始会话。单采集源；成员手机默认不采音。
4. **流程**：打开权限→检测实际采样率→抗混叠重采样→按 sample_index 分片→WS 认证→服务端队列→VAD/ASR；记录 source epoch 及 session clock 对应，监控 gap。
5. **规则**：每包 1600 样本，最后 flush 可短；seq 从 0 单调；服务端拒绝重复/错误长度；audio clock 起点由 Core 收到开始信号时的 t_session_ms 固定，按 sample_index 映射，不相信客户端 wall clock。暂停时停送并 flush/reset，恢复新 epoch。队列上限 2s，拥堵丢旧未处理包并发 gap，不补静音伪作发言。RMS(dBFS) 默认 −40dB，连续 3 帧进入 speech、连续 10 帧退出；开发集校准。活动时长来自 VAD，ASR endpoint 用于截句。
6. **状态**：IDLE→REQUESTING→STREAMING→GAP/FAILED→STREAMING 或 MANUAL；结束 STOPPED。
7. **边界**：权限拒绝、采样率不同、浏览器锁屏、切换设备、掉线；重复包去重、跳序标缺口，不倒放。
8. **降级**：明确麦克风/网络异常，保留计时和手动选段；重连创建新 epoch，不重传过期音频；保存原音默认关闭。
9. **伪代码**：`if consent && host && running: queue(frame); if full: drop_old(); emit_gap(); worker.consume()`。
10. **测试**：合成正弦重采样、长度/乱序/重复、权限拒绝、真实麦克风、断流恢复、未授权无落盘。
11. **完成标准**：真实设备连续 10min 可采音，流与时钟可关联；2s 队列上限、异常有可见提示，手动继续。
12. **扩展**：`AudioSource`、`SpeechProvider`；多麦/远程需新 source_id、偏差估计和重叠去重。

## 03 ASR（A09）
1. **目标**：真实流式中英转录，事件循环不阻塞。
2. **输入/输出**：AudioFrame；TranscriptChunk {chunk_id, source_id, epoch, start_ms,end_ms,text,language,kind,confidence,active_speech_ms}。
3. **前置**：模型文件/许可校验、健康探测、有效音频 epoch。
4. **流程**：worker 为每 epoch 新建 stream，accept waveform→decode ready frames→partial 推送（仅预览）→endpoint/finalize→final 持久化→reset stream。结束 flush；gap 则 reset 并标明缺口。
5. **规则**：partial 同 chunk_id 可替换，最多 5Hz；final 每 chunk 只提交一次；空文本不驱动对齐。时间范围覆盖输入样本，不凭模型虚构字级时间戳；模型无置信度返回 null；语言按可见脚本判 zh/en/mixed/unknown，不冒充语言模型概率。语音输出延迟记录 end 到 server accept。
6. **状态**：INIT→READY→STREAMING→DEGRADED/UNAVAILABLE→READY；旧 epoch final 禁止影响当前进度。
7. **边界**：很长无 endpoint 20s 触发分段，短噪声过滤；中英混合分别计量；VAD/ASR 不一致仍保留证据。
8. **降级**：模型缺失/超时/服务异常→MANUAL；重试本地最多 2 次；缺许可不下载；可选已授权备选，不默默切云。
9. **伪代码**：`on_frame -> recognizer.accept(); while ready: decode(); emit_partial(); if endpoint: emit_final_once(); reset()`。
10. **测试**：fixtures 测消息契约；独立真实语音 CER/WER/延迟；中断和迟到结果。
11. **完成标准**：M2 至少一种真实 ASR 运行，最终 M4 通过 TESTING；任何模拟转录都在模拟会话中标识。
12. **扩展**：`SpeechProvider.start/accept/flush/close`，统一输出；词典/云 ASR 通过 adapter。

## 04 发言人识别（A11/B02/B04）
1. **目标**：识别交接，不把“下面请 B”当 B 已开口。
2. **输入/输出**：final、候选成员、当前页/段、顺序、自我介绍、可选 speaker embedding；IdentityObservation（候选/score/证据/原因）。
3. **前置**：HOST 手动确认初始成员；成员姓名/别名非空且同会话不重复，声纹自愿可选。
4. **流程**：匹配“接下来请/由 X”“now X will…”→建立候选 HANDOFF；后续独立 final 检查真实自我介绍“我是/我叫 X / I am X”或归属明确段落；候选稳定后提交。手动选择立即覆盖推断。
5. **规则**：基线分数=0.45×段落归属匹配(0..1)+0.35×有效自我介绍(0/1)+0.10×当前页归属(0/1)+0.10×交接/顺序支持(0/1)。不把交接当自我介绍；引用、否定、同名歧义不计。有效自我介绍+候选一致可单 final 确认（段落/页支持或主持手动）；否则两条不同 final 中同候选，score≥0.65、与次候选差≥0.15，且至少有独立文本/声纹信号。声纹增强采用 B04 经开发集归一分数，权重记录；不能只凭顺序。候选 10s 无证据→UNKNOWN，原确认者保留但新语音不计其语速/覆盖，提示主持确认。手动选择后 5s 内禁止自动换人，除非主持解除。
6. **状态**：ACTIVE→HANDOFF→VERIFY→ACTIVE(new)/UNKNOWN；manual override 记录原因。
7. **边界**：换序、陌生声音、短发言、两人同讲、无姓名、旧观察；保留当前确认状态、不假定真实身份。
8. **降级**：关闭 B/C 使用基线+手动；低分显示 UNKNOWN，不自动改预算。
9. **伪代码**：`if handoff_only: set_candidate(); return; scores=rank(final,context); if manual: commit; elif verified(scores): core.commit_speaker(); else: await_evidence()`。
10. **测试**：A 引用 B、真实交接、临时换序、自我介绍、噪声/未知、手动锁定；B 做无/有声纹对照。
11. **完成标准**：真实留出测试达到 TESTING 身份指标；虚假交接零强制切换；人工可纠正。
12. **扩展**：`IdentityProvider.observe(chunk,context)`；只返回候选与分数，Core 决定。

## 05 自动跟稿 / Alignment（A10/B03）
1. **目标**：实时定位段落，光标可前后移动，不等于覆盖。
2. **输入/输出**：最近 2 条 final（最多 12s，禁止跨身份/epoch）、当前段、计划所选 variants、页码、身份；AlignmentObservation。
3. **前置**：计划冻结、真实 final、非 manual-only；从首段或主持指定光标起。
4. **流程**：token NFKC/casefold/去标点；候选当前段±2、当前页、当前确认成员段；对候选 variant block 窗口评分，不确定则全计划搜索；用 recent finals 稳定候选→提交 cursor 或 UNCERTAIN/OFF_SCRIPT。
5. **规则**：对每个 block 使用与观测 token 数接近（±25%，至少 1）的连续 token 窗口，取最大 `lex=0.6*(1-edit_distance/max_len)+0.4*multiset_bigram_F1`（单 token 用 unigram）。`score=0.80*lex+0.08*speaker_match+0.07*page_match+0.05*transition_prior`；无页/身份项记 0（不重标化）；prior 当前/相邻=1，其余 0。候选先按段取 max，避免同段两个 block 造成虚假竞争。若同一候选两次不同 final score≥0.72、margin≥0.12 且 lex≥0.65，提交；单条 score≥0.88、margin≥0.18、lex≥0.85 可立即提交（至少 5 tokens）。分数是启发式，不是概率。若局部不满足，做全局比较；全局高分与原局部冲突时按同样稳定规则。连续 3 条低分 final 或累计 8s 有语音未确认→OFF_SCRIPT；新可靠证据→RECOVER→TRACKING。跳过段仍未覆盖，回讲不清除覆盖；重复段不会重复推进。手动选段后清空候选窗口。
6. **状态**：MANUAL/TRACKING→UNCERTAIN→OFF_SCRIPT→RECOVER→TRACKING；任意可手动；暂停冻结。
7. **边界**：短词、共享套话、相邻段相似、否定、空转录、改写、重复、低置信、异步迟到。只在当前 epoch/plan/state_rev 及匹配 cursor context 时应用观察。
8. **降级**：冻结最后确认光标，允许主持选段；B03 超时/禁用使用 A baseline；未匹配不标已讲。
9. **伪代码**：`cands=nearby+slide+speaker; ranked=rank(cands); if not strong: ranked=rank(all); if stable_and_margin: core.apply_cursor(); else: core.mark_uncertain()`。
10. **测试**：逐字、同义改写、跳段、回讲、重复、同一 final 重放、旧结果；对照 lexical vs semantic。
11. **完成标准**：留出集 ≥85% 已确认准确率及覆盖率等 TESTING 门槛；误推进可复现统计。
12. **扩展**：`AlignmentProvider.observe(chunk,context)`；B semantic 只替代打分与检索，不直接更新 cursor。

## 06 论点覆盖（A10/B05）
1. **目标**：用真实语音/人工确认识别 claim 是否讲到，独立于 cursor。
2. **输入/输出**：已确认身份与段落、final 证据、claim/block 文本、人工命令；CoverageRecord(status, evidence_chunk_ids, actor, reason)。
3. **前置**：claim 已在冻结计划；语音 evidence 不跨 gap；人工确认需要授权。
4. **流程**：对当前/回讲段的 claim 与 recent final 比对（首次进入段可按实际证据在同一批处理中提交 cursor 后再确认 coverage，Core 使用最新结构版本，不将同一原始观察的旧版本直接复用）；逐项标记 PARTIAL/UNCERTAIN/COVERED；重复出现增加证据；主持可纠正。
5. **规则**：初始 UNSEEN；A baseline 仅当一个完整 claim block（至少 5 tokens）在真实 final 或连续窗口中按 token 顺序完整出现，且关键数字/否定标记一致，才自动 COVERED；截短或词序未完整且相似≥0.55→PARTIAL；有歧义/冲突/否定变化→UNCERTAIN。未匹配保持 UNSEEN。COVERED 不因回讲或低分下降，人工撤回需原因并写事件。仅人工或高可信证据可以 COVERED；B 语义/NLI 只能提出候选，对数字/否定无法验证保持 UNCERTAIN。ETA 与调度只把 COVERED 当已讲。
6. **状态**：UNSEEN→PARTIAL/UNCERTAIN→COVERED；人工允许撤回到 UNCERTAIN/UNSEEN；保留原事件。
7. **边界**：必讲遗漏、跳页、语音缺口、相似但相反命题、同词重复；不可由位置推断覆盖。
8. **降级**：不确定保留，人工确认；没有音频/转录时只能依据人工，不生成证据。
9. **伪代码**：`if valid_evidence and ordered_full_match and key_tokens_match: propose_covered; elif conflict: uncertain; elif partial: partial; core.validate_and_commit()`。
10. **测试**：准确原句、否定反转、数字变化、漏讲、重复、跳段/回讲、人工撤回；计算 precision/recall。
11. **完成标准**：必讲内容不因光标跳过而被视为已覆盖；错误确认受 TESTING 约束；证据可追溯。
12. **扩展**：`CoverageProvider`、跨段语义重复、离线 LLM 复盘（只建议）。

## 07 ETA（A12）
1. **目标**：预测个人/团队剩余需时、估计区间、风险和最低可行时长。
2. **输入/输出**：confirmed speaker、final tokens、VAD active ms、coverage、selected variants、预算/elapsed；ETA {remaining_ms, low_ms, high_ms, min_required_ms nullable, confidence, pace}。
3. **前置**：有效冻结计划；同一成员真实有效语音；无样本用先验并标 LOW。
4. **流程**：每个 final 按 zh/en tokens 分开计；若混合，按各语种先验时长比例分配活动时长，仅为估计；滚动 30s 有效语音，EMA α=0.25；每 2s 更新；计算剩余 block 与后续交接/停顿；风险节流。
5. **规则**：默认 zh 220 字/min、en 130 words/min；舒适上限默认 1.15×个人先验，可在准备设定。观测语速限制在 zh 60–400、en 50–250（异常样本丢弃）；累计≥10s 且该语言≥15 tokens 才 MEDIUM，≥25s 且 ≥3 final、无 gap/OFF_SCRIPT 才 HIGH。`speech_ms=60000*(zh_units/zh_rate+en_units/en_rate)`；同段已 COVERED block 移出剩余成本，未确认仍计；无 claim 的过渡 block 在段落结束后移出，当前段保守计。段落顺序的已离开段不计预计时长，但未 COVERED 必讲保留为遗漏风险；调度若无法在未来覆盖则不可行，需主持回讲。默认停顿=活动时长×0.12（有近 30s 静默记录时用比例 clamp 0..0.5），成员切换 2s/次，媒体等待默认 0 且可配置。预算个人=assigned_ms-used_ms（不截断超时统计，UI 剩余显示 max0）；总剩余=total-elapsed；团队 ETA 求各剩余段预测加一次每个 handoff。区间用近窗口 p20/p80 速率（≥5 合法观测），否则速率±25%；这叫估计区间，不是统计置信区间。预测中值连续 3 个更新超预算≥10s 且置信度非 LOW 才预警；恢复低于5s 连续3次清除，提示冷却10s。舒适提速仅在 required pace≤上限且不超过当前合理语速 15% 时建议；否则优先压缩。
6. **状态**：LOW/MEDIUM/HIGH；risk NORMAL→WARN→NORMAL；会话暂停停止 elapsed，ASR 中断/未知身份降低置信。
7. **边界**：零语速、负剩余、无语音、跳段、回讲、未知成员、超时后继续；不将缺口当静默，最短方案不存在 min_required_ms=null。
8. **降级**：手动光标+先验预测，标低置信度；无模型保持真实计时，不伪造速度。
9. **伪代码**：`rate=ema(valid_samples); remaining=uncovered_selected_future_blocks; eta=duration(remaining,rate)+overheads; interval=rate_bounds; warn=hysteresis(eta-budget)`。
10. **测试**：210 英文词、120wpm、75s 无 overhead→105s 需时、超30s；零样本、暂停、混合、停顿、风险抖动。
11. **完成标准**：确定性算例正确、无除零、区间顺序合法；真实 MAE 达 TESTING 门槛。
12. **扩展**：`RateEstimator`/`EtaEstimator`；历史排练先验、校准区间。

## 08 动态调度（A13/A14）
1. **目标**：在时间紧张时提出信息损失小的未来调整；无解诚实提示。
2. **输入/输出**：不可变计划/当前 snapshot、已覆盖 claims、锁定已开始段、各成员已耗用、预算、置信度；Proposal 或 INFEASIBLE/UNKNOWN。
3. **前置**：有有效未来段与已审核分支；不在 PAUSED/ENDED 自动求解；仅风险触发或主持主动请求。M1 手动预算只验证不自动压缩；无真实 ETA 时仅验证守恒、最低预算、已耗时及内容合法性，不要求估时可行。
4. **流程**：固定历史及当前已开始段的 variant；列举每个未来未开始段可选 approved variant；根据 ETA 估时（决策时快照，后续重验）；检查依赖和必讲；求解→产生一至两个有意义的方案（存在才展示）→主持+受影响成员确认→一次原子提交。
5. **规则**：硬约束：每个未来段选一个已审核 variant；mandatory 及后续选中 claim 的 prerequisites 必须在先前 COVERED 或此前/当前/未来顺序中有未结束 block 可讲；已离开段的未覆盖 mandatory 若无未来路径则 INFEASIBLE；不得改已开始段；每位未来有工作成员的剩余预算≥max(0,min_total-used) 且≥其预计所需时间（含分摊到该成员的 handoff；向后成员计）；各成员总 assigned≥used（历史固定），sum assigned ≤ total；所有成员已用时间求和=elapsed（暂停排除；交接及 UNKNOWN 区间扣最后确认成员预算直到新 speaker 确认，复盘则把 UNKNOWN 标为未知身份，不冒充该成员真实语音）。舒适速度不超用户上限。软目标字典序：先最小化被舍弃且未 COVERED 的非必讲 claim 权重和，再最小化提速惩罚（相对当前速率超过部分的比例之和），再最小化改动分支数+预算变化绝对值/1000，最后按稳定 segment/variant ID 字典序。先试当前语速、再允许≤舒适上限的可选提速；不必穷举连续速度，候选为当前/1.1×/舒适上限去重。每段时长 ceil 到 1000ms 保守，枚举最多 100,000 组合或 250ms（先到为准），branch-and-bound；有合法 best-so-far 可标“限时可行，非全局最优”；超时无解→UNKNOWN，不称不可能。预算分配：先 `used + max(min_remaining,ceil(estimated_remaining))`，剩余 slack 按原目标预算差额从大到小填回、平手按成员顺序，再给最后有工作成员；若无未来成员剩余留 reserve。确认前重算硬约束/过期，不自动删必讲。
6. **状态**：DRAFT→PENDING→PARTIALLY_ACKED→APPLIED；也可 REJECTED/EXPIRED/WITHDRAWN；PENDING 与 PARTIAL 不改变权威计划。每个受影响 member 加 HOST 都必须同意，HOST 兼成员的 token 必须具备对应身份或明确单人模式；确认记录去重。
7. **边界**：成员提前结束、不可压缩、已开始段、时间耗尽、并行确认、两提案冲突；前序已用不减，拒绝不改状态。当前段结束前只可调整未来未开始段；允许在当前段讲话期间确认未来预算/稿件，但正在说的段不可换稿。
8. **降级**：无合法方案显示最低必讲成本或未知、预计超时，允许主持选择继续/回讲/结束；不能通过改总时长或删锁定论点规避。LLM 不参与硬约束求解。
9. **伪代码**：`candidates=approved_future(); for combo in bounded_search: if feasible_claims_and_order: budgets=allocate(combo); if feasible(budgets): keep_best(cost); return proposal_or_status; core.confirm_revalidate_apply()`。
10. **测试**：至少20种合成（可行/无解/超时搜索/必讲/依赖/不同 min budget/已开始段/并发/过期）；真实制造超时并接受。
11. **完成标准**：硬约束 100% 通过，未批准方案 0 提交；真实两端同步；无解状态可解释。
12. **扩展**：`SchedulePolicy.propose(snapshot)->Result`；CP-SAT、缺席改派、实时生成候选通过新审核流程。

## 09 内容压缩（A08/A07.1/A08.1）
1. **目标**：为未来段落提供可审核且可逆的压缩分支。
2. **输入/输出**：full blocks、mandatory/依赖、目标时长、语言；候选 variant + claim mapping + estimated duration。
3. **前置**：有原稿和明确锁定论点；LLM 可选且文本外传需授权。
4. **流程**：M3 作者手工录 short/minimal/skip；M5 可由 LLM 按目标压缩→schema 验证→逐句对照→人工批准；调度只选批准版本，成员可看 diff 与收益后同意。
5. **规则**：删除 optional 或缩短例子；必讲含原数字、限定词及逻辑；mandatory 不可移除，先决关系全局检查。审核需文本实际语义而非自称保留。已开始段分支不切换；尚未开始段可在提案确认后改变 selected_variant_ids，不改 plan revision。拒绝保持原稿；切换后如想恢复必须新提案，历史不可改。未批准的 AI 文本仅在编辑/排练预览标识，不进入实时自动选择。
6. **状态**：DRAFT→APPROVED/REJECTED；修改产生新 draft；已批准版本在冻结 plan 不可变。
7. **边界**：没有合法 short、LLM 幻觉、压缩反而更长、关键数字变动；收益≤0 的候选不自动推荐。
8. **降级**：无 API/格式错误用人工已审核分支；没分支就只提速/预算提示或不可行。
9. **伪代码**：`draft=author_or_llm(); validate_refs_and_mandatory(); human_review(); freeze(); scheduler.select(approved_only)`。
10. **测试**：删除 mandatory、改数字、依赖冲突、未审分支、已开始段、回退原稿；人工审阅记录。
11. **完成标准**：合法压缩可被自动提案；不发生无确认换稿；所有未批准/非法分支拒绝。
12. **扩展**：`VariantGenerator`；在线新文本需生成新审核分支及受控未来迁移，P2，不重写历史。

## 10 多端同步（A03/A04/A05/A14/A17/A19）
1. **目标**：一个服务器权威状态，多个角色一致且信息隔离。
2. **输入/输出**：Command、Observation、权威 EventEnvelope、role snapshot、ack/error；客户端只缓存。
3. **前置**：角色 token 验证、会话锁、schema 版本兼容。
4. **流程**：命令验证→检查幂等 ID/version/permission→reducer 生成事件→SQLite 同事务写 event+snapshot/command result→广播角色投影；重连返回 role snapshot(seq) 后续按序增量。
5. **规则**：`seq` 每个持久事件+1；`state_rev` 只在决策相关结构变化（phase、cursor、confirmed speaker、coverage、selected variant、budget、slide、plan context）+1，预测、转录、ack、提示、时钟 tick 不增加。自动异步观察带 basis_state_rev、epoch、plan_rev，迟到且不匹配丢弃（允许在同结构版本内按 chunk 顺序处理）。提案绑定 state_rev、plan_rev、expiry=created+15000ms（活跃时钟）及实际预算；到期、结构变化或重新求解则过期，确认重新验证剩余时间，拒绝过期。ACK 不改变 state_rev；同一命令 ID 原结果重放不重复提交，ID+不同 payload 返回 DUPLICATE_CONFLICT。HOST 权威时钟 monotonic；pause 停 elapsed；checkpoint 每秒持久化；服务器崩溃恢复为 PAUSED，时间停在最后 checkpoint，记录 gap，不推测缺失时间。投影/观众收到白名单公开字段，不发送私密内容（不能只 CSS 隐藏）。
6. **状态**：session DRAFT/READY/RUNNING/PAUSED/ENDED/ABORTED；connection CONNECTING/ONLINE/STALE/OFFLINE/RECONNECTING；proposal 独立状态；见 CONTRACTS。
7. **边界**：多端同时操作、旧版本、重复/乱序、未知 event、客户端时钟漂移、崩溃；消息 gap 请求快照，不能按本地猜测补齐。
8. **降级**：离线只读缓存及估算倒计时，显示“离线估计”；禁止排队提交陈旧调度；HOST 可本地手动计时，恢复明确对账。增强失效关闭，核心保留。
9. **伪代码**：`with session_lock: if duplicate: return original; authorize; check_rev; events=reduce(); tx_write(events,snapshot,result); broadcast(projected);`。
10. **测试**：同日志重放、过期提案、重复 ID、断线/重启、越权、投影 payload、并发确认与 ack。
11. **完成标准**：4 终端 10min，LAN P95≤500ms，断10s恢复一致；无重复提交、无私密泄露。
12. **扩展**：数据库/transport adapter、角色投影、可选静态 provider，不引入动态插件市场。

## 11 复盘（A18/C03/C04/B09）
1. **目标**：真实演讲的可追溯证据、时间线与多轮改善；不是 AI 主观打分。
2. **输入/输出**：冻结 plan、event log、音频/视频索引（可无）、coverage、proposal；ReplayBundle、报告、脱敏 JSON/文本。
3. **前置**：日志完整或明确 gap；角色有权；音频回听仅同意保存。
4. **流程**：按 seq 重放→按 t_session_ms 构建轨→提取指标→关联 chunk/segment/claim/event→点击跳到证据；对比不同 revision 仅稳定 claim ID 对齐或显式映射。
5. **规则**：成员实际发言用时为 confirmed speaker 活跃区间（未知标 unknown 不归属）；预算消耗仍按 Core used_ms（UNKNOWN 暂扣最后确认成员预算），两者分别显示；覆盖率=covered mandatory/mandatory_total（分母0为 null）；漏讲=未覆盖 mandatory，UNCERTAIN 单列；重复=已 covered claim 新证据事件，不能等同文本相似；超时=max(0,elapsed-total)；干预收益估计与实际耗时分开；语速来自 VAD/真实 final。未录音显示不可回听，报告不造内容；模拟事件全程标识。删除隐私数据时保留最小非内容事件/哈希不可逆或删除整会话，标明 redacted，不承诺完整重放。
6. **状态**：BUILDING→READY/PARTIAL/FAILED；播放本地独立于 live 状态。
7. **边界**：无媒体、转录缺口、录音删除、未知身份、跨版本映射不明、只手动会话。
8. **降级**：仅事件与手工证据浏览，导出明确 missing；AI 分析失败不影响基本复盘。
9. **伪代码**：`events=sort_by_seq(); verify_no_duplicate(); state=replay(events); tracks=project(events); metrics=derive(tracks); return with_evidence_and_gaps()`。
10. **测试**：同日志同指标、缺音频、红acted 日志、跳段/重复/unknown、跨 revision、导出权限。
11. **完成标准**：真实演讲结束后可浏览事件、转录、成员时长、干预及证据；无媒体仍可用；导出不泄露秘密。
12. **扩展**：`MediaStore`、专业多轨、字幕导出、AI 分析仅附证据，不改权威状态。
