# 测试、数据与量化验证

## 数据/模型
M0/M1/M3 的核心为规则、状态机、图与约束算法，不训练模型；M2 真实预训练 ASR，B03 多语 embedding、B02 声纹预训练。优先推理和调阈值，不从零训练。可选 LLM 只文本结构化/候选/复盘；实际授权、价格、许可核验后使用。没有 GPU 时以 CPU 小模型；性能证据决定是否替换。

采集建议（待实际招募/同意）：至少 3–4 位自愿成员、至少 12 段2–5分钟中英演讲（V3 最低6–10段，升级为 12 以便独立划分），含两场完整多人演练（建议每场10分钟）。覆盖照稿、改写、跳段、回讲、否定/改数字、脱稿、讲者交接/换序、自我介绍/引用他人、英文/中文/混合、教室噪声、断流、长停顿。每人额外自愿录20–40s参考声纹，和评估录音分离。开发语料 6 段、调参3 段、留出3 段（完整场次独立，其中至少1场多人；总分钟数不足可增加，不随机切同录音跨集合）；留出集只评估一次定稿，可保留预先确定的多场以复测；禁止用其调阈值。未知讲者测试用未 enrollment 的同意人员。混合语言逐语种标注，不以英语准确率代表中文。记录设备、OS、浏览器、音频环境与许可。

本地私有 `private/dataset/`（gitignore）存音频及授权；公开只放人工合成/获明确公开许可且脱敏的标注样例。标注 JSONL 示例：`{"session_id":"synthetic01","start_ms":1000,"end_ms":4000,"speaker_id":"a","segment_id":"s1","claim_id":"c1","coverage":"COVERED","transcript":"example","language":"en","scenario":"read","source":"SIMULATION"}`。真实标注由听者按时间段标身份/段/claim/否定与 gap；两人可抽查争议并保留 unknown。数据删除后指标报告可保留匿名汇总，不公开声纹/录音。

## 测试层级与目标命令
A 主线已具备单元、集成、浏览器自动化和本地公开录音检查。实测范围见 [A 主线验证](A_VERIFICATION.md)。B 的评估 CLI 由 B 独立交付。
```sh
# A01 安装 requirements/dev、npm ci、锁文件后
python -m pytest src/tests/unit -q
python -m pytest src/tests/integration -q
python -m playwright install chromium
python -m pytest src/tests/e2e -q
npm --prefix src/apps/web run typecheck
npm --prefix src/apps/web run build
python src/scripts/evaluate.py --split heldout --provider basic --dataset private/dataset --report data/reports/basic.json
```
- 单元：纯算法（编译、对齐、coverage、ETA、调度、reducer）含边界/异常；固定种子/虚拟时钟，避免 sleep 随机失败。
- 契约：schema、跨字段约束、fixture replay、provider、角色 DTO、错误码；前后端同一 fixtures；缺测试/0 collected/skip 不算通过。
- 集成：真实 DB 事务、WS、幂等、权限、重连、迟到、ASR adapter 真实文件及故障注入；不依赖外网的自动化 mock 必须标明。
- E2E：pytest-playwright（A01 配置测试服务器 fixture），真实 UI 命令与多 browser context；投影网络响应检查。真实设备（≥2、目标4）与麦克风单独手工/脚本验证，不可用 mock 当真实。
- 实测报告：版本/commit、平台、数据 split、数量、命令及退出码、指标分母/区间、失败案例、真实/模拟、是否达标、回退。模板 `src/tests/report-template.md`。

## 量化验收（目标，不是已测结果）
| 模块 | 指标/定义 | 门槛/处理 |
|---|---|---|
| ASR | 中文 CER=(S+D+I)/字数；英文 WER 同词；分别报告；final latency=接收 final − 音频 end，RTF=处理时长/音频时长 | M4 真实中英测试各至少一段；报告 CER/WER 不设伪精确硬阈，final P95≤3s（端点后的服务器接收时间，按音频时钟校准），RTF≤1，10min 无持续积压；若失败切备选并重测 |
| Alignment | 已确认且可标注的段落准确率；coverage=确认的可判定语音窗口/全部可判定窗口；错误推进次数；OFF_SCRIPT 恢复时延 | M4 确认准确率≥85%、coverage≥60%（补充默认）、手动可接管；报告错推/恢复 P50/P95；未匹配不算正确；未达 BLOCKED |
| Identity | 正确确认 speaker 时长/全部有标注且非重叠语音时长（unknown 计未正确）；另报告 unknown、错误切换及延迟 | M4 ≥90%（含有效手动确认，另报告纯自动准确率与手动次数，不得伪称自动达到）；串场误切0于固定用例；B 增强需独立自动指标及不劣化核心 |
| Coverage | 自动 COVERED precision、recall，mandatory false-positive | 固定数字/否定/跳段用例 0 错误 COVERED；留出自动 precision≥95%（若无自动确认报告 n/a，不达自动目标，基线需真实至少1次自动确认）；人工修正保留证据 |
| ETA | 真实结束前30–90秒多个预测点，MAE=mean(abs(predicted_remaining−actual_remaining))；有提案应用则截断该预测窗口，另报 | M4 MAE≤15s；报告按正常/脱稿/噪声与低置信分组，至少10个独立预测点，分母公开；区间覆盖率报告 |
| Scheduler | ≥20个确定性合成用例，含可行/不可行、限时、依赖、mandatory、预算、并发/过期 | 100% 硬约束、非法应用0；真实至少一次合法自动提案接受并同步；无解诚实提示 |
| 多端 | LAN 从服务器提交至各端显示 P95（服务端/客户端时钟偏差校正或同机可控时间）；4终端10min；断线10s后快照一致 | P95≤500ms，重复应用0、私密泄露0；真实≥2物理设备、4终端可多标签补足；失败 BLOCKED |
| 复盘 | log 重放相同快照、指标 evidence 可跳转、缺音频/删除降级 | 100% 固定用例；真实会话有转录、干预事件、计时；没有同意录音则无需媒体 |
| 安全 | 未授权命令/公开响应/密钥扫描/上传限制/删除 | 0 越权、0 泄露；失败即阻塞 |

这些目标沿用 V3（85%、90%、15s、20调度、4端500ms），补充 coverage 和 latency 门槛；若需改变须用户/A 明确批准并记录，不可由 Agent 降低。M2 可小规模 smoke，M4 必须完成真实留出/设备验证；如客观不可满足，交付部分完成并列限制。增强实验只在相同留出集冻结后对照：顺序/页码→文本→语义→声纹，固定速度→EMA，固定压缩→约束优化；同时报告准确率、覆盖、延迟、资源、失败样本，不能以离线高分替代真实 E2E。用户效果对照：同队相似讲稿先普通计时器，再 Rehearsal（可随机交叉次序）对比超时、漏讲、操作次数/主观负担；不宣称统计显著。
