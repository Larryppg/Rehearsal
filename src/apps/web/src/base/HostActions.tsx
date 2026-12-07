import { type FormEvent, useState } from 'react';
import type {
  Command, PlanRevision, RoleToken, SessionSnapshot,
} from '../../../../packages/contracts/types';
import { api, formatClock, message } from './api';

type Props = {
  plan: PlanRevision; state: SessionSnapshot; access: RoleToken; disabled: boolean;
  dispatch: (action: Command['action'], payload?: Command['payload']) => Promise<void>;
};
export default function HostActions({ state, plan, access, disabled, dispatch }: Props) {
  const [audience, setAudience] = useState('DISPLAY');
  const [invite, setInvite] = useState<{ code: string; expires_at: string }>();
  const [budgets, setBudgets] = useState<Record<string, number>>({});
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const proposal = state.proposal;
  const pending = proposal && (proposal.status === 'PENDING' || proposal.status === 'PARTIALLY_ACKED');
  const active = !['ENDED', 'ABORTED'].includes(state.phase);

  async function createInvite(event: FormEvent) {
    event.preventDefault();
    setInvite(undefined);
    setBusy(true);
    setError('');
    try {
      const member = audience.startsWith('member:') ? audience.slice(7) : null;
      setInvite(await api('/sessions/' + state.session_id + '/invites', access.token,
        { role: member === null ? audience : 'MEMBER', member_id: member }));
    } catch (reason) {
      setError(message(reason));
    } finally {
      setBusy(false);
    }
  }

  return <div className="host-actions">
    {pending && <section className="room-panel proposal-card">
      <div className="panel-heading"><h2>{proposal.kind === 'AUTO' ? '超时调整提案' : '预算提案'}</h2>
        <span>剩余 {Math.max(0, Math.ceil((proposal.expires_ms - state.elapsed_ms) / 1000))} 秒</span></div>
      <p>{proposal.explanation}</p>
      <ol className="budget-list">{plan.members.filter(item => proposal.affected_member_ids.includes(item.id)).map(item =>
        <li key={item.id}><span>{item.display_name}</span>
          <span>{formatClock(state.budget_ms[item.id])} → {formatClock(proposal.budget_ms[item.id])}</span></li>)}</ol>
      {proposal.savings_ms > 0 && <p>预计节约 {formatClock(proposal.savings_ms)}</p>}
      {plan.segments.filter(segment => proposal.selected_variants[segment.id] !== state.selected_variants[segment.id]).map(segment =>
        <details key={segment.id}><summary>第 {segment.order + 1} 段稿件变化</summary>
          <p>当前：{segment.variants.find(item => item.id === state.selected_variants[segment.id])?.blocks.map(block => block.text).join(' ')}</p>
          <p>调整后：{segment.variants.find(item => item.id === proposal.selected_variants[segment.id])?.blocks.map(block => block.text).join(' ') || '跳过此段'}</p>
        </details>)}
      <p className="muted">已确认 {proposal.acked_actor_ids.length} / {proposal.required_actor_ids.length}</p>
      <div className="room-actions">
        <button className="primary" disabled={disabled || proposal.acked_actor_ids.includes(access.actor_id)}
          onClick={() => dispatch('proposal.approve', { proposal_id: proposal.id })}>主持确认</button>
        <button disabled={disabled} onClick={() => dispatch('proposal.reject',
          { proposal_id: proposal.id, reason: '主持拒绝提案' })}>拒绝</button>
        <button disabled={disabled} onClick={() => dispatch('proposal.withdraw',
          { proposal_id: proposal.id, reason: '主持撤回提案' })}>撤回</button>
      </div>
    </section>}
    {!pending && proposal && <p className="muted">提案{({ APPLIED: '已应用', REJECTED: '被拒绝', EXPIRED: '已过期',
      WITHDRAWN: '已撤回', DRAFT: '待提交', PENDING: '待确认', PARTIALLY_ACKED: '待确认' })[proposal.status]}</p>}
    {active && <details className="room-panel"><summary>投影与翻页</summary>
      <label className="field">公开页
        <select value={state.slide_id ?? ''} disabled={disabled} onChange={event =>
          dispatch('slide.set', { slide_id: event.target.value || null })}>
          <option value="">无公开页</option>
          {plan.slides.map(slide => <option value={slide.id} key={slide.id}>{slide.order + 1} · {slide.public_title}</option>)}
        </select>
      </label>
    </details>}
    {active && <details className="room-panel"><summary>邀请成员或投影</summary>
      <form onSubmit={createInvite}>
        <label className="field">邀请角色
          <select value={audience} onChange={event => setAudience(event.target.value)}>
            <option value="DISPLAY">投影</option><option value="AUDIENCE">观众</option>
            {plan.members.map(item => <option key={item.id} value={'member:' + item.id}>{item.display_name}</option>)}
          </select>
        </label>
        <button disabled={disabled || busy}>生成一次性邀请</button>
      </form>
      {invite && <label className="field">邀请链接
        <input readOnly onFocus={event => event.target.select()} value={location.origin + '/join#' +
          new URLSearchParams({ room: state.session_id, code: invite.code })} />
      </label>}
    </details>}
    {active && <details className="room-panel"><summary>手动调整预算</summary>
      <form onSubmit={event => {
        event.preventDefault();
        setError('');
        const budget_ms = Object.fromEntries(plan.members.map(item => [item.id, budgets[item.id] ?? state.budget_ms[item.id]]));
        const reserve_ms = plan.total_ms - Object.values(budget_ms).reduce((sum, amount) => sum + amount, 0);
        if (reserve_ms < 0) {
          setError('成员预算合计超过团队总时长。');
          return;
        }
        void dispatch('proposal.create', { kind: 'MANUAL_BUDGET', budget_ms, reserve_ms,
          selected_variants: state.selected_variants, reason: '主持提交的预算调整' });
      }}>
        {plan.members.map(item => <label className="field" key={item.id}>{item.display_name}（秒）
          <input type="number" min="0" step="0.001" required value={(budgets[item.id] ?? state.budget_ms[item.id]) / 1000}
            onChange={event => setBudgets(previous => ({ ...previous, [item.id]: Math.round(Number(event.target.value) * 1000) }))} />
        </label>)}
        <button disabled={disabled}>提交预算提案</button>
      </form>
    </details>}
    {error && <p className="alert" role="alert">{error}</p>}
  </div>;
}
