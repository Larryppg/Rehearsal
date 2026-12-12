import type { ReactNode } from 'react';
import type {
  Command, CoverageRecord, MemberView, PlanRevision, Segment, SessionSnapshot,
} from '../../../../packages/contracts/types';
import { formatClock } from '../base/api';
import './tokens.css';
import './console.css';

type Room = {
  elapsed: number;
  online: boolean;
  busy: boolean;
  dispatch: (action: Command['action'], payload: Command['payload']) => void;
};
type Host = Room & {
  role: 'host'; state: SessionSnapshot; actorId: string; plan: PlanRevision;
  navigation?: ReactNode; controls?: ReactNode;
};
type Member = Room & { role: 'member'; state: MemberView };

function approved(segment: Segment, variants: Record<string, string>) {
  return segment.variants.find(item => item.id === variants[segment.id] && item.status === 'APPROVED');
}

function pending(proposal: SessionSnapshot['proposal'] | MemberView['proposal']) {
  return proposal && ['PENDING', 'PARTIALLY_ACKED'].includes(proposal.status);
}

function exactTime(ms: number) {
  return formatClock(ms) + (ms % 1000 ? '.' + String(ms % 1000).padStart(3, '0').replace(/0+$/, '') : '');
}

function Script({ segment, selected, coverage, mark, disabled }: {
  segment: Segment; selected: Record<string, string>; coverage: Record<string, CoverageRecord>;
  mark?: (id: string, done: boolean) => void; disabled: boolean;
}) {
  const variant = approved(segment, selected);
  if (!variant) return <p className="xp-alert">没有可用的已审核选稿，请联系主持人。</p>;
  return <article className="c-script">
    <h3>第 {segment.order + 1} 段 · {({ full: '完整稿', short: '精简稿', minimal: '极简稿', skip: '跳过' })[variant.kind]}</h3>
    {variant.blocks.map(block => {
      const id = block.claim_id;
      const done = !!id && coverage[id]?.status === 'COVERED';
      return <div key={block.id} className="c-block" data-covered={done}>
        <p>{block.text}</p>
        {id && mark && <button disabled={disabled} onClick={() => mark(id, done)}>
          {done ? '已讲 · 撤回' : '标为已讲'}
        </button>}
      </div>;
    })}
    {variant.transition && <p className="xp-note">{variant.transition}</p>}
  </article>;
}

function Budget({ name, used, budget }: { name: string; used: number; budget: number }) {
  return <div className="c-budget">
    <div><span>{name}</span><span>{formatClock(used)} / {exactTime(budget)}</span></div>
    <progress aria-label={name + '预算使用情况'} max={Math.max(1, budget)} value={Math.min(used, Math.max(1, budget))} />
    {used > budget && <span className="xp-alert">已超时 {formatClock(used - budget)}</span>}
  </div>;
}

function Changes({ segments, before, after }: {
  segments: Segment[]; before: Record<string, string>; after: Record<string, string>;
}) {
  return segments.filter(segment => before[segment.id] !== after[segment.id]).map(segment => {
    const old = approved(segment, before);
    const next = approved(segment, after);
    if (!old || !next) return <p key={segment.id} className="xp-alert">无法核对第 {segment.order + 1} 段。</p>;
    const removed = old.blocks.filter(block =>
      block.claim_id && !next.blocks.some(item => item.claim_id === block.claim_id));
    return <details key={segment.id}>
      <summary>第 {segment.order + 1} 段稿件变化</summary>
      <p>当前稿 · {old.blocks.map(block => block.text).join(' ') || '跳过此段'} {old.transition}</p>
      <p>新稿 · {next.blocks.map(block => block.text).join(' ') || '跳过此段'} {next.transition}</p>
      {removed.length > 0 && <p>移除内容 · {removed.map(block => block.text).join(' ')}</p>}
    </details>;
  });
}

function ProposalPanel(props: Host | Member) {
  const { state, elapsed, online, busy, dispatch } = props;
  const proposal = state.proposal;
  if (!proposal || !pending(proposal)) return null;
  const seconds = Math.ceil((proposal.expires_ms - elapsed) / 1000);
  const stale = seconds <= 0 || proposal.basis_state_rev !== state.state_rev;
  const disabled = busy || !online || stale || !['READY', 'RUNNING', 'PAUSED'].includes(state.phase);
  let acknowledged: boolean;
  let uncertain = false;
  let missingScript: boolean;
  let summary: ReactNode;
  let title: string;
  if (props.role === 'host') {
    const { state, plan, actorId } = props;
    const change = state.proposal!;
    const auto = change.kind === 'AUTO';
    const estimate = state.estimates.find(item => item.member_id === null);
    uncertain = auto && (state.phase !== 'RUNNING' || state.asr_state !== 'STREAMING' ||
      state.identity_state !== 'ACTIVE' || ['UNCERTAIN', 'OFF_SCRIPT'].includes(state.track_state) ||
      !estimate || estimate.confidence === 'LOW' || estimate.basis_state_rev !== state.state_rev);
    missingScript = plan.segments.some(item =>
      !approved(item, state.selected_variants) || !approved(item, change.selected_variants));
    title = auto ? '超时调整提案' : '预算提案';
    acknowledged = change.acked_actor_ids.includes(actorId);
    summary = <>
      <p>{change.explanation}</p>
      {plan.members.filter(person => change.affected_member_ids.includes(person.id)).map(person =>
        <p key={person.id}>{person.display_name} · {exactTime(state.budget_ms[person.id])} → {exactTime(change.budget_ms[person.id])}</p>)}
      {auto && <p>预计节约 {exactTime(change.savings_ms)} · {estimate?.confidence === 'HIGH' ? '样本充分' :
        estimate?.confidence === 'MEDIUM' ? '样本已达基线' : '样本不足'}</p>}
      <Changes segments={plan.segments} before={state.selected_variants} after={change.selected_variants} />
      <p>已确认 {change.acked_actor_ids.length} / {change.required_actor_ids.length}</p>
    </>;
  } else {
    const { state } = props;
    const change = state.proposal!;
    title = '请确认我的调整';
    acknowledged = change.own_ack;
    missingScript = state.own_segments.some(item =>
      !approved(item, state.own_selected_variants) || !approved(item, change.own_selected_variants));
    summary = <>
      <p>我的预算 · {exactTime(state.budget_ms)} → {exactTime(change.own_budget_ms)}</p>
      <Changes segments={state.own_segments} before={state.own_selected_variants} after={change.own_selected_variants} />
    </>;
  }
  return <section className="c-proposal">
    <div className="xp-heading"><h2>{title}</h2><span>{stale ? '提案已过期' : '剩余 ' + seconds + ' 秒'}</span></div>
    {summary}
    {!online ? <p className="xp-alert">离线期间无法提交。</p> :
      missingScript ? <p className="xp-alert">无法核对完整选稿，请联系主持人。</p> :
        uncertain && <p className="xp-alert">语音或定位不确定，暂时无法批准自动调整。</p>}
    <div className="c-vote">
      <button className="primary" disabled={disabled || acknowledged || uncertain || missingScript}
        onClick={() => dispatch('proposal.approve', { proposal_id: proposal.id })}>
        {acknowledged ? '已确认' : props.role === 'host' ? '主持确认' : '确认调整'}
      </button>
      <button disabled={disabled} onClick={() =>
        dispatch('proposal.reject', { proposal_id: proposal.id, reason: '不同意本次调整' })}>拒绝</button>
      {props.role === 'host' && <button disabled={disabled} onClick={() =>
        dispatch('proposal.withdraw', { proposal_id: proposal.id, reason: '主持撤回调整' })}>撤回</button>}
    </div>
  </section>;
}

function HostConsole(props: Host) {
  const { plan, state, online, busy, elapsed, dispatch } = props;
  const segment = plan.segments.find(item => item.id === state.cursor);
  const covered = plan.claims.filter(claim => state.coverage[claim.id]?.status === 'COVERED').length;
  const disabled = busy || !online || !['RUNNING', 'PAUSED'].includes(state.phase);
  return <section className="experience c-console" aria-label="专业主持台">
    <div className="xp-panel">
      <div className="xp-heading"><h2>当前讲稿</h2><span>已讲 {covered} / {plan.claims.length} 个论点</span></div>
      {segment ? <Script segment={segment} coverage={state.coverage} selected={state.selected_variants}
        disabled={disabled} mark={(id, done) => dispatch('coverage.set', {
          claim_id: id, status: done ? 'UNSEEN' : 'COVERED', reason: '主持在控制台确认',
        })} /> : <p className="xp-note">选择起始段落后开始计时。</p>}
      {props.navigation}
    </div>
    <aside className="xp-panel c-clock">
      {props.controls ?? <><h2>团队计时</h2><strong className="c-time">{formatClock(elapsed)}</strong></>}
      <ProposalPanel {...props} />
      <h3>成员用时</h3>
      {plan.members.map(person => {
        const current = state.active_speaker === person.id;
        const extra = current && state.phase === 'RUNNING' ? Math.max(0, elapsed - state.elapsed_ms) : 0;
        return <Budget key={person.id} name={person.display_name + (current ? ' · 当前' : '')}
          used={state.used_ms[person.id] + extra} budget={state.budget_ms[person.id]} />;
      })}
    </aside>
  </section>;
}

function MemberConsole(props: Member) {
  const { state, online, busy, elapsed, dispatch } = props;
  const mine = state.active_speaker === state.member_id;
  const running = state.phase === 'RUNNING';
  const used = state.used_ms + (mine && running ? Math.max(0, elapsed - state.elapsed_ms) : 0);
  const current = state.own_segments.find(item => item.id === state.cursor);
  const records = Object.values(state.own_coverage);
  const covered = records.filter(record => record.status === 'COVERED').length;
  const eta = state.eta;
  const uncertain = ['UNCERTAIN', 'OFF_SCRIPT'].includes(state.track_state) || state.identity_state !== 'ACTIVE';
  const cue = !online ? '离线估计，保留上次同步的讲稿。' :
    !running || pending(state.proposal) ? '' :
    uncertain ? '定位不确定，请留意主持人的提示。' :
    mine ? '轮到你发言' : state.entry_eta_ms !== null ? '预计 ' + formatClock(state.entry_eta_ms) + ' 后登场' : '';
  return <section className="experience c-console" aria-label="专业成员提词">
    <div className="xp-panel">
      <div className="xp-heading"><h2>{current ? '当前段落' : '我的讲稿'}</h2><span>已讲 {covered} / {records.length} 个论点</span></div>
      {state.own_segments.length === 0 && <p className="xp-note">尚未分配讲稿。</p>}
      {(current ? [current] : state.own_segments).map(segment => <Script key={segment.id} segment={segment}
        disabled={true} coverage={state.own_coverage} selected={state.own_selected_variants} />)}
    </div>
    <aside className="xp-panel c-clock">
      <h2>我的剩余预算</h2>
      <strong className="c-time">{formatClock(state.budget_ms - used)}</strong>
      <Budget name="我的用时" used={used} budget={state.budget_ms} />
      {cue && <p className="c-cue" role="status">{cue}</p>}
      {eta && running && online && <p className="xp-note">{eta.confidence === 'LOW' || eta.basis_state_rev !== state.state_rev
        ? '语速样本不足' : '预计需时 ' + formatClock(eta.low_ms) + '–' + formatClock(eta.high_ms)}</p>}
      <ProposalPanel {...props} />
      {!mine && (running || state.phase === 'PAUSED') && <button disabled={busy || !online}
        onClick={() => dispatch('speaker.request', { speaker_id: state.member_id, reason: '成员已准备发言' })}>申请发言</button>}
    </aside>
  </section>;
}

export default function Console(props: Host | Member) {
  return props.role === 'host' ? <HostConsole {...props} /> : <MemberConsole {...props} />;
}
