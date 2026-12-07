# 扩展规范（保留 V3 全部 11 项）
静态模块、接口注入、feature flags；无需动态插件平台。A02 schema、fixtures 先冻结，C/B 可以在 M0 后提前研发；真实集成在 M4 通过后。每条支线可禁用，失败不影响基础功能；不直接写 core，所有建议经 command/observation。每条默认关闭。

| 支线/flag/入口 | 输入/依赖与实现 | 独立运行/验收及降级 |
|---|---|---|
| Rehearsal Lab `LAB` / 排练室 | event replay、SchedulePolicy；故障注入/换序/超时；单独 simulation session | fixture 重放一致，模拟横幅/导出，真实 session 不受影响；C06 |
| Q&A Arena `QA` / 答辩练习 | plan/授权材料、LLM 可选；状态 QUESTION→ASSIGNED→ANSWERING→FOLLOWUP→REVIEW | 每问题附原材料定位或标无证据；无 LLM 使用人工题；正式禁隐蔽代答；C05 |
| Audience Signal `AUDIENCE` / join | PublicView、feedback.submit、当前 slide/time；匿名可选、1人/5s限速去重 | 观众无法读私密数据、反馈跳转时间；断线不回填错误页；C07 |
| PPT Bridge `PPT_BRIDGE` / 主持设置 | SlideProvider、用户授权；监听原生页变化/遥控，最终页码 Core 确认 | 实际 PowerPoint 平台验证，断开手动页码；动画兼容不承诺；C08 |
| Live Captions `CAPTIONS` / 公开字幕 | speech.final→原文→可选异步翻译，术语词典；公开需要授权 | 原文不等译文，译文超时标缺失，不阻塞 ASR，投影仅公开字幕；C09/B08 |
| Async Rehearsal `ASYNC` / 异步排练 | plan、独立媒体索引/时钟，拼接虚拟时间线，模拟前序超时 | 输出 SIMULATION，不称真实同场；缺片段明确 gap；C10.1 |
| Team Handoff `HANDOFF` / 缺席处理 | 未来段落改派、依赖、成员确认，生成新修订迁移提案（需新增版本化契约） | 已开始/历史不变；未审核不能改派；不可行显示人工选择；C10.2 |
| Personal Cue `PERSONAL_CUE` / 个人提示 | CueSink、权限，手机横屏/手表震动/耳机；10s 节流 | 设备授权与锁屏实际测试，失败手机基础提示；C11.1 |
| Media Sync `MEDIA_SYNC` / 多轨复盘 | MediaStore、source clock offset、音视频/录屏索引 | 真实两轨对齐、缺轨/上传失败保留事件；录音同意，导出受限；C11.2 |
| Hybrid Sessions `HYBRID` / 远程参与 | SpeechProvider 多音源、时钟偏差、重复语音处理，独立 source_id | 模拟延迟+实际远程测试，设备身份不是说话人；失败单源；C12.1 |
| Export & Connect `EXPORT_CONNECT` / 导出 | ReplayBundle、SRT/VTT/JSON/讲稿修订，第三方接口授权 | 时间戳、角色/脱敏测试；校园接口未授权则禁用；C12.2 |

可选 B09：重复 claim、离线 AI 复盘，证据引用、非事实错误判断；B08：术语词典及中英混合识别，独立对照。产品优先组合 Lab+Q&A（若时间允许再 Audience）；技术优先声纹+语义/PPT/字幕。不要全做。

接口新增必须遵循 CONTRACTS，P1/P2 不得成为 P0 隐藏依赖。模块注册写 `ProviderMeta`，通过服务器 composition root 的显式映射；启动失败 disabled。UI 独立 route/slot，基础 route 保留；可选输出用命名空间及版本 schema，未定义的消息不得发送给 Core。新增环境变量默认 false，配置文档、测试、可见降级同时交付。
