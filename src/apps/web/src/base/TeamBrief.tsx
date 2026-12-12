import type { PlanRevision, SessionSnapshot, Variant } from '../../../../packages/contracts/types';
import { formatClock } from './api';
import './teamBrief.css';

// The server locates a segment, not a word. Never promote interim ASR to a cue.
export function Cue({ variant }: { variant?: Variant }) {
  const [first, second] = variant?.blocks.flatMap(b => b.text.trim().split(/(?<=[。！？!?])|(?<=\.)\s+/u)).filter(Boolean) ?? [];
  return <div className="live-cue">
    <b>当前段首　{first || '请核对原文'}</b>
    {second && <div>下一句　{second}</div>}
  </div>;
}

export function ScriptChange({ before, after }: { before?: Variant; after?: Variant }) {
  if (!before || !after) return <p>稿件不完整，请与主持核对后再确认。</p>;
  // Only describe a deletion if the new script is an exact ordered subset.
  let index = 0;
  const cut = before.blocks.filter(block => {
    const next = after.blocks[index];
    if (!next || next.id !== block.id || next.text !== block.text || next.claim_id !== block.claim_id) return true;
    index++;
    return false;
  });
  if (index !== after.blocks.length || after.transition !== before.transition)
    return <p>内容有改写，请展开核对两版原文。</p>;
  const cue = cut[0] === before.blocks[0] && !after.transition ? after.blocks[0] : undefined;
  return <div className="script-change">
    {cut.map(block => <p key={block.id}>省去 · <del>{block.text}</del></p>)}
    {cue && <strong>生效后下一句<br/>{cue.claim_id && '保留论点 · '}{cue.text}</strong>}
    {after.blocks.filter(block => block.claim_id && block !== cue).map(block =>
      <p key={block.id}>保留论点 · {block.text}</p>)}
    {!cue && <small>请展开核对原文与衔接句</small>}
  </div>;
}

export function TeamBrief({ plan, state, online }: {
  plan: PlanRevision; state: SessionSnapshot; online: boolean;
}) {
  const ready = state.phase === 'READY' || state.phase === 'DRAFT';
  const proposal = state.proposal;
  const pending = proposal && ['PENDING', 'PARTIALLY_ACKED'].includes(proposal.status)
    && proposal.expires_ms > state.elapsed_ms && proposal.basis_state_rev === state.state_rev ? proposal : null;
  const eta = state.estimates.find(item => item.member_id === null &&
    item.confidence !== 'LOW' && item.basis_state_rev === state.state_rev);
  const finish = online && eta ? plan.total_ms - eta.slack_ms : null;
  const scale = Math.max(plan.total_ms, finish ?? 0);
  const width = (ms: number) => 100 * ms / scale + '%';
  const approved = plan.segments.filter(segment => segment.variants.some(v =>
    v.kind !== 'full' && v.status === 'APPROVED')).length;
  const current = plan.segments.findIndex(s => s.id === state.cursor);
  const active = plan.segments[current];
  const next = current < 0 ? null : plan.segments.slice(current + 1).find(s => s.speaker_id !== state.active_speaker);
  const name = (id?: string | null) => plan.members.find(m => m.id === id)?.display_name ?? '待定';
  function row(label: string, budgets: Record<string, number>, reserve: number) {
    return <div className="brief-row"><span>{label}</span><div className="brief-track">
      {plan.members.map((m, i) => <span key={m.id} style={{ width: width(budgets[m.id]) }}
        title={m.display_name + ' ' + formatClock(budgets[m.id])}>
        {i < 26 ? String.fromCharCode(65 + i) : i + 1} {formatClock(budgets[m.id])}</span>)}
      {reserve > 0 && <small className="brief-reserve" style={{ width: width(reserve) }}
        title={'预留 ' + formatClock(reserve)} />}
    </div></div>;
  }
  return <section className="team-brief" aria-label="全队时间轴">
    {ready && <>
      <strong>开场检查</strong> · {online ? '主持已连接' : '主持离线'} · {approved} 段有已审核备选稿
      <p>{state.audio_consent ? '已授权采音' : '未授权采音'} · {state.record_audio ? '允许保存原音' : '不保存原音'} ·
        {state.asr_state === 'STREAMING' ? ' 语音识别中' : ' 语音未运行，可手动计时和选段'}</p>
      <small>请逐一核对成员手机是否加入、投影是否只显示公开内容。</small>
    </>}
    {(!ready || pending) && <>
      <div className="brief-head"><span>限时 <b>{formatClock(plan.total_ms)}</b></span>
        {finish !== null ? <strong>预计总时长 {formatClock(finish)}
          {finish > plan.total_ms && <em> · 预计超时 +{formatClock(finish - plan.total_ms)}</em>}</strong>
          : <span>{online ? '等待可靠预测' : '离线 · 仅显示上次同步的预算'}</span>}
        {pending && <b>已确认 {pending.acked_actor_ids.length} / {pending.required_actor_ids.length} · 原稿仍有效</b>}
      </div>
      <div className="onstage">当前 {name(state.active_speaker)}　{next ? '下一位 ' + name(next.speaker_id) : ''}</div>
      {active && <Cue variant={active.variants.find(v => v.id === state.selected_variants[active.id])}/>}
      <details key={pending?.id ?? 'base'} open={!pending}><summary>预算明细 · 调整不代表实际节时</summary>
      {row('现行预算', state.budget_ms, state.reserve_ms)}
      {pending && row('待确认', pending.budget_ms, pending.reserve_ms)}
      <small>
        {(state.reserve_ms > 0 || !!pending?.reserve_ms) && <>　预留 {formatClock(state.reserve_ms)}
          {pending && ' → ' + formatClock(pending.reserve_ms)}</>}
        {pending && '　预算调整不代表已节约时间'}</small>
      </details>
    </>}
    <details><summary>核对必讲与前置论点 · {plan.claims.filter(c => c.mandatory).length} 项必讲</summary>
      {plan.segments.map((segment, i) => <div key={segment.id}>
        <b>第 {i + 1} 段 · {name(segment.speaker_id)}</b>
        {plan.claims.filter(c => segment.claim_ids.includes(c.id) && c.mandatory).map(c =>
          <p key={c.id}>{c.text}{c.requires.map(id => <small key={id}>　依赖「{plan.claims.find(p => p.id === id)?.text}」</small>)}</p>)}
      </div>)}
    </details>
  </section>;
}
