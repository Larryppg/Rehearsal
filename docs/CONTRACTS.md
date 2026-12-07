# Contracts — v1.0.0

唯一 wire schema：`src/packages/contracts/schema.json`，JSON Schema Draft 2020-12。各 `$defs` 可独立引用；Python Pydantic/TS 类型从此生成或手写并测试一致。字段单位/默认值见 schema 与本页，所有字段 required（包括可 null 的字段）；未定义字段拒绝，版本升级见末尾。示例见 `src/tests/fixtures/`。本页规定跨字段语义，JSON Schema 不能代替图、权限和时间验证。

## 1. 基础类型
ID：1–80 字符 ASCII `[A-Za-z0-9_.:-]`，项目/会话可用 UUID；服务端生成。时间：`*_ms` 非负整数毫秒（delta/slack 可负），UTC wall time 只用于审计 ISO8601 字符串，不能驱动现场时钟。`seq`/`state_rev` 非负整数，最大 JS safe integer；`score` 0..1 启发式，非概率；无值 null（不填 0 代替）。文字 UTF-8；语言 zh/en/mixed/unknown；预算总量 1s–4h。数组顺序有意义，ID 唯一性和引用合法由业务校验；所有 map key 为 ID。defaults：初始化 cursor=null，active_speaker=null，coverage=UNSEEN，variants=full，budget=target_ms，elapsed=0，state_rev=0，seq=0，mode 由创建者明确选择，record_audio=false，audio_consent=false，estimates=[]，identity_candidate=null，source=REAL（只有真实运行/手动）或 SIMULATION（任何 fixture 输入）。`simulation` 会话不可转为 REAL。原始录音是私有数据，不放 fixture。

## 2. PlanRevision / 计划
`Project {id,title}`；`PlanRevision {id,project_id,revision,language,total_ms,status,members,slides,segments,claims,handoffs}`。成员含 ID、display_name、aliases、target_ms、min_ms、zh/en pace prior 与 comfortable max。segment 的 order 连续从 0 起、speaker_id、slide_ids、claim_ids、variants；claim 有独立 ID、text、mandatory、weight(1..100)、requires IDs、evidence_ref(nullable，如 slide:s1)、critical_tokens（数字/否定等人工锁定）。variant 含 kind full/short/minimal/skip、blocks（text/claim_id/units）、status、reviewed_by/reviewed_at、transition；同段一个 full，启动所选 full 均 APPROVED；skip block 可以只包含过渡；无 block 表示零时长。`requires` 必须满足时间先后与 DAG，引用全局唯一。`PlanRevision.status=FROZEN` 后不允许 PATCH。

## 3. 状态、事件及命令
`SessionSnapshot` 为内部权威完整状态；另含 audio_consent（处理音频的明确授权）、estimates（最新 ETA 数组）、identity_candidate（候选成员 ID 或 null）。包括 mode/source、phase、plan_rev、seq/state_rev、elapsed_ms、speaker/identity_state、cursor/track_state、slide_id、selected_variants、budget_ms、used_ms、reserve_ms、coverage、started_segments、proposal、asr_state。`used_ms` 用于预算，所有 active elapsed 归最后确认成员（UNKNOWN 时仍扣其预算但复盘 speaker=null、单独 unknown 时长）；RUNNING 必须有 confirmed speaker，初始由 HOST 指定。`sum(used_ms)=elapsed_ms`（允许在快照时推进时钟）；`sum(budget_ms)+reserve_ms=total_ms`，未调度的自然超时可能 used>budget；禁止已应用新方案违反约束。current segment 一旦选中并进入 RUNNING 即 marked started；回讲进入过的段不能自动改 variant。

`EventEnvelope` 所有事件包含 schema_version="1.0.0"、event_id、session_id、seq、t_session_ms、actor_id、plan_rev、state_rev、source、type、payload。持久事件 payload discriminated union，未知结构拒绝；角色投影可以返回 `event.redacted` 仅占 seq/时间（不泄露 actor/内容）。广播只在 DB 提交成功后；每个角色序列连续，隐藏事件用 redacted 占位。初始化 `session.created` 携带 snapshot(seq=1,state_rev=0)；reducer 从它起按 seq 应用后续事件。`session.phase` 对应 phase、elapsed/used/active speaker/started 段；`speaker.changed`、`cursor.changed`、`coverage.changed`、`slide.changed`、`proposal.changed`、`schedule.applied` 含必要新值；`speech.final` 仅真实或模拟已标识；`eta.updated` 低频存储；`audio.gap`、`asr.changed`、`session.recovered`、`identity.changed`、`tracking.changed`、`feedback.added`。非结构状态事件不递增 state_rev，`session.phase`/speaker/cursor/coverage/slide/schedule/recovered 才递增；identity/tracking 异常使自动提案不可应用，确认时再次检查（手动预算草案不需 ASR）。`event.redacted` 仅传输，不能写权威日志。任何事件带 elapsed snapshot (`clock` 字段) 用于 replay 校正，暂停/崩溃 gap 可重放。`speech.partial` 是瞬时 WS message，不是 durable event。`session.phase` 在首次 RUNNING 时将 identity_state=ACTIVE 并清空候选，resume 保留已确认身份；`identity.changed` 更新候选，`speaker.changed` 清空候选；`eta.updated` 替换 estimates。`audio.consent_changed` 更新 audio_consent/record_audio，撤销时停止音频、record_audio=false；该事件是结构变化，增加 state_rev 并令旧提案失效。推断窗口、活动 epoch、候选超时及手动锁定计时为运行时上下文，崩溃恢复清除并进入人工确认，不能从旧音频继续推断。

`Command` 包含 command_id, session_id, actor_id（服务端从 token 校验，不能冒充）、expected_state_rev, action, payload。结构命令检查当前 state_rev；ACK 不改变 state_rev，仍要求对应 proposal basis；重复 ID 返回已存结果，payload 不同拒绝。`CommandResult` ok/code/message/current_state_rev/event_seq；成功 code OK，失败不写结构状态。HTTP 错误与 WS error envelope 同码：BAD_SCHEMA(400), UNAUTHENTICATED(401), FORBIDDEN(403), NOT_FOUND(404), REV_CONFLICT(409), DUPLICATE_CONFLICT(409), PROPOSAL_EXPIRED(409), INVALID_STATE(409), CONSTRAINT_VIOLATION(422), PAYLOAD_TOO_LARGE(413), RATE_LIMIT(429), PROVIDER_UNAVAILABLE(503), INTERNAL(500)。不得回显密钥、栈或私人内容。

## 4. 状态机
| 机器 | 状态/转换 | Guard / 副作用 |
|---|---|---|
| Session | DRAFT→READY→RUNNING↔PAUSED→ENDED；READY/RUNNING/PAUSED→ABORTED | DRAFT 未发布草案；创建冻结 plan 直接发 READY；START 需 HOST 指定首 speaker 与 cursor；暂停/恢复新音频 epoch；ENDED/ABORTED 终止不可 reopen（新会话复用 plan）；server recovery PAUSED，补 gap。 |
| Tracking | MANUAL↔TRACKING→UNCERTAIN→OFF_SCRIPT→RECOVER→TRACKING | final 匹配证据、稳定阈值见 BUSINESS_LOGIC；手动点击不清覆盖；PAUSED/ENDED 停自动推断。 |
| Identity | ACTIVE→HANDOFF→VERIFY→ACTIVE/UNKNOWN | 串场不提交；10s 候选超时；HOST 接管并锁 5s。UNKNOWN 保留 confirmed speaker 供预算，证据不归属。 |
| Connection (client) | CONNECTING→ONLINE→STALE→OFFLINE→RECONNECTING→ONLINE | heartbeat 2s；6s 无响应 STALE、10s OFFLINE；退避 1/2/4/8s 上限8，恢复快照；不得离线提交。 |
| Proposal | DRAFT→PENDING→PARTIALLY_ACKED→APPLIED；PENDING/PARTIAL→REJECTED/EXPIRED/WITHDRAWN | 提案创建绑定 rev、active elapsed expiry 15s；仅 HOST/受影响 member ACK；所有 required ACK 后 Core 检查 rev、expiry、预算、约束并原子 apply；任一拒绝终止；HOST withdraw；新的结构事件使旧提案失效并发 EXPIRED。暂停冻结有效期但恢复结构 rev 使其过期。 |
| Provider/extension | DISABLED→STARTING→READY→DEGRADED/FAILED→DISABLED/STARTING | 静态开关；健康探测与有限重试；无权限/超时返回可识别错误；禁用自动回到 baseline。 |
| ASR | INIT→READY→STREAMING→DEGRADED/UNAVAILABLE→READY / STOPPED | source epoch 独立，旧 epoch 结果不提交；final 只一次。 |

## 5. HTTP、WebSocket 与权限
统一 `/api/v1`，本机 host 通过 HOST_SECRET 换短期会话令牌；生产公网使用 TLS、显式 host 登录；同一角色不能凭 client 给出的 role/actor 越权。加入码至少 128-bit 随机、按角色一次性/短期（默认 15min），邀请链接用 fragment 或手工输入，HTTP POST body 交换 session token（随机 256-bit，默认 8h，DB 仅哈希）；禁止 query string 携 token；主持可撤销。投影令牌只授 DISPLAY。Origin 白名单，上传大小校验，CORS 不用 `*`。所有写 API HOST 或指定 member scope。

| Endpoint | 请求 / 成功响应 | 权限/错误 |
|---|---|---|
| POST /api/v1/auth/host | `{secret}` → `{token,expires_at}` | 本机/授权 host；限速，生产必须 HTTPS |
| POST /api/v1/projects | `{title}` → Project | HOST |
| POST /api/v1/projects/{id}/plans | PlanRevision draft → draft | HOST；400/422 |
| POST /api/v1/projects/{id}/plans/compile | `{source_text,language,members,total_ms}` → PlanRevision DRAFT | M5 授权 LLM；失败保留输入 |
| POST /api/v1/plans/{id}/freeze | `{revision}` → frozen PlanRevision | HOST；所有必要审核完整 |
| POST /api/v1/sessions | `{plan_rev,mode,source,record_audio}` → SessionSnapshot | HOST，REAL 不接受 fixture provider |
| POST /api/v1/sessions/{id}/invites | `{role,member_id|null}` → `{code,expires_at}` | HOST |
| POST /api/v1/sessions/{id}/join | `{code}` → `{token,role,actor_id,expires_at}` | 限速/过期拒绝 |
| GET /api/v1/sessions/{id}/snapshot | role snapshot | 所有授权角色，仅白名单 |
| POST /api/v1/sessions/{id}/commands | Command → CommandResult | 与 WS 同一处理函数 |
| WS /api/v1/sessions/{id}/ws | 首包 `{kind:"auth",token,last_seq:null|int}`，随后 snapshot→events、command→result、ping/pong | 5s 未认证关闭；seq gap 请求 snapshot；快照发出与订阅在同锁下 |
| WS /api/v1/sessions/{id}/audio | 首包 auth，`audio.start` 元数据，随后 binary frames | 仅 HOST，RUNNING、有同意；不得在 control WS 发送原声 |
| GET /api/v1/sessions/{id}/replay | ReplayBundle / 脱敏 export | HOST 默认；成员仅授权自己数据，观众/投影拒绝 |
| DELETE /api/v1/sessions/{id}/media | `{confirmed:true}` → 删除结果 | HOST 明确确认；隐私 redaction 记录 |
| GET /api/v1/health | `{status,asr,version}` | 不含敏感信息 |

HTTP 创建/加入/邀请和 WS auth/audio.start 的具体请求类型见 schema `CreateSession`、`HostAuthRequest`、`InviteRequest`、`JoinRequest`、`RoleToken`、`WsAuth`、`AudioStart`。M5 上传 `/api/v1/projects/{id}/assets` multipart，仅 HOST，允许 PDF/PPTX/text，30MB，校验 MIME/签名、拒绝路径穿越、禁止执行宏。成员编辑草稿可在 P1 明确分配授权后增加，不默认。

### 角色和命令表
HOST：session.ready/start/pause/resume/end/abort，speaker.set，cursor.set，coverage.set，slide.set，tracking.set，audio.consent，schedule.request，proposal.create/approve/reject/withdraw；MEMBER 只可 proposal.approve/reject（其本人受影响）、speaker.request（建议不自动变更）；AUDIENCE 仅 feedback.submit（支线）；DISPLAY 无写权限。HOST 独立确认自己分配的段时允许同时代表自己的 member_id，不能替其他真实成员确认；单人模式仅一成员时不需要额外设备 ACK。正式模式受比赛规则限制，可关闭干预和辅助。

`audio.consent` 的 allowed=false 时 record_audio 必须 false；允许处理不等于允许保存，只有 allowed=true 且 record_audio=true 才落盘。HOST 在所有相关参与者同意后方可发此命令；创建会话默认未授权，即使请求保存也不开始处理，必须显式 consent。`schedule.request` 仅 HOST，RUNNING 且具备当前真实估计时有效。提案过期由服务端 tick 检查。

手动预算（M1）用 `proposal.create` payload 选项 `kind=MANUAL_BUDGET`、budget_ms/selected_variants 等，Core 检验不变更已开始内容；M1 尚无真实 ETA，手动预算只验预算守恒、最低预算、已耗时和内容约束，不要求估时可行，不将手动调整称为自动优化；M3 自动提案才必须验 ETA 成本。M3 自动提案由 Scheduler 内部生成 `proposal.changed`（不开放客户端 AUTO payload）；HOST 可发 `schedule.request` 请求重算，后续同确认路径。无有效压缩分支时 manual 也不得破坏 min/mandatory/依赖。

### 角色投影
HOST 可读完整 snapshot；MEMBER 返回 session/phase/seq/state_rev/elapsed、active_speaker/identity/track、自己的 segments/selected variants/coverage/budget/used、eta 与登场预测、属于自己的 proposal 变更与确认状态；其他成员稿/完整 transcript 不默认发送。DISPLAY/AUDIENCE 仅 session_id,phase,seq,elapsed（可公开设置关闭）、slide_id,public_slide,public_caption nullable；无私密提示、身份、预算、transcript、proposal。所有快照、事件和 REST 资源在服务端过滤。角色 DTO 不复用完整 snapshot 类型，字段白名单见 schema `MemberView`/`PublicView`；MemberView 中 cursor 只有归属本人时保留，否则 null；own_coverage 的 reason/evidence 仅本人相关且不暴露其他成员语音。增量对不可见事件发送 redacted 或角色 `view.updated` DTO（schema 定义），避免泄漏。

### 音频帧与 ASR 观察
`audio.start` `{source_id,epoch,sample_rate:16000,channels:1,format:"pcm_s16le"}`；server 返回 epoch 对应 session 起点。binary header 8 字节：uint32 LE seq + uint32 LE sample_index，之后 PCM；正常 3200 bytes，flush 允许≤3200且偶数；frame 长度与偏移检查，不接受超 4h。最终 `TranscriptChunk` 的 start/end 是 session 毫秒，active_speech_ms≤end-start；`kind=partial/final`。`Observation` 包含 provider_id,kind,basis_state_rev,plan_rev,epoch,chunk_id,candidate_id(nullable),score,margin,evidence_chunk_ids,reason；coverage 提案额外 `coverage_status` nullable。只在对应当前会话的真实 final、epoch/版本合法时接受，不直接当权威事件。

## 6. 适配器（静态 DI）
Python Protocol（异步任务通过 worker 调用，核心函数同步纯逻辑）：
```python
class SpeechProvider(Protocol):
    def start(self, source_id: str, epoch: int) -> None: ...
    def accept(self, pcm: bytes, sample_index: int) -> list[TranscriptChunk]: ...
    def flush(self) -> list[TranscriptChunk]: ...
    def close(self) -> None: ...
class AlignmentProvider(Protocol):
    def observe(self, chunk: TranscriptChunk, ctx: AlignmentContext) -> list[Observation]: ...
# IdentityProvider/CoverageProvider 同形；ctx 只读 plan/snapshot/recent_chunks
class SchedulePolicy(Protocol):
    def propose(self, snapshot: SessionSnapshot, plan: PlanRevision, estimates: list[Eta]) -> ScheduleResult: ...
class SlideProvider(Protocol):
    def current(self) -> str | None: ...
class CueSink(Protocol):
    def deliver(self, cue: dict) -> None: ...
class MediaStore(Protocol):
    def get_index(self, session_id: str) -> list[MediaIndex]: ...
```
Context = `{plan,snapshot,recent_chunks}`（以 schema AlignmentContext 为准）。增强模块只产 Observation/建议/自有视图；运行时只注册固定实现，`ProviderMeta` 声明 ID、版本、兼容 contract、enabled；失败 flag 回退。C 用 fixtures 与公开 DTO 构建，禁止直接调用 Core reducer 修改状态。

## 7. 版本与变更
schema_version 固定 v1.0.0；新增可选字段必须有默认值、旧 reader 兼容测试与新 schema version；当前严格校验，未知字段不得直接接受，协商版本或明确升级。破坏性变更 v2，迁移器/旧 reducer 与 fixtures 保留。A 批准共享 schema、事件、错误码、角色变化，PR 写 DECISIONS、迁移、回归；B/C 不自行变更。历史事件不可重写，隐私删除例外且复盘标 redacted。
