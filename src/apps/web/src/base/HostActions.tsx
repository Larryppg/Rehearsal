import { type FormEvent, useEffect, useRef, useState } from 'react';
import type {
  Command, PlanRevision, RoleToken, SessionSnapshot,
} from '../../../../packages/contracts/types';
import { api, formatClock, message } from './api';

type Props = {
  plan: PlanRevision; state: SessionSnapshot; access: RoleToken; disabled: boolean;
  dispatch: (action: Command['action'], payload?: Command['payload']) => Promise<void>;
};
export function BaseProposal({ state, plan, access, disabled, dispatch }: Props) {
  const proposal = state.proposal;
  const card = useRef<HTMLElement>(null);
  useEffect(() => {
    if (proposal?.kind === 'MANUAL_BUDGET' && proposal.status === 'PENDING')
      card.current?.scrollIntoView({ block: 'nearest' });
  }, [proposal?.id, proposal?.kind, proposal?.status]);
  if (!proposal || !['PENDING', 'PARTIALLY_ACKED'].includes(proposal.status)) return null;
  const stale = proposal.expires_ms <= state.elapsed_ms || proposal.basis_state_rev !== state.state_rev;
  const changes = plan.segments.filter(segment => proposal.selected_variants[segment.id] !== state.selected_variants[segment.id]);
  const missing = proposal.required_actor_ids.filter(id => !proposal.acked_actor_ids.includes(id));
  const peers = missing.filter(id => id !== access.actor_id).length;
  const affected = plan.members.filter(m => proposal.affected_member_ids.includes(m.id)).map(m => m.display_name);
  const waiting = [missing.includes(access.actor_id) && '主持', peers > 0 &&
    (peers === affected.length ? affected.join('、') : affected.join('、') + ' 中的 ' + peers + ' 人')].filter(Boolean);
  return <section ref={card} className="room-panel proposal-card host-decision">
      <div className="panel-heading"><h2>{proposal.kind === 'AUTO' ? '超时调整提案' : '预算提案'}</h2>
        <span>剩余 {Math.max(0, Math.ceil((proposal.expires_ms - state.elapsed_ms) / 1000))} 秒</span></div>
      {!stale && <strong>待确认 · {waiting.join('、')}　原稿仍有效</strong>}
      <p>{proposal.explanation}</p>
      <ol className="budget-list">{plan.members.filter(item => proposal.budget_ms[item.id] !== state.budget_ms[item.id]).map(item =>
        <li key={item.id}><span>{item.display_name}</span>
          <span>{formatClock(state.budget_ms[item.id])} → {formatClock(proposal.budget_ms[item.id])}</span></li>)}</ol>
      {proposal.savings_ms > 0 && <p>预计节约 {formatClock(proposal.savings_ms)}</p>}
      {changes.map(segment =>
        <details key={segment.id}><summary>第 {segment.order + 1} 段稿件变化</summary>
          <p>当前：{segment.variants.find(item => item.id === state.selected_variants[segment.id])?.blocks.map(block => block.text).join(' ')}</p>
          <p>调整后：{segment.variants.find(item => item.id === proposal.selected_variants[segment.id])?.blocks.map(block => block.text).join(' ') || '跳过此段'}</p>
        </details>)}
      {changes.flatMap(s => plan.claims.filter(c => c.mandatory && s.claim_ids.includes(c.id)).map(c =>
        <p key={c.id} className="protected-claim">必讲 · {c.text}
          {plan.segments.filter(later => later.order > s.order && plan.claims.some(other =>
            later.claim_ids.includes(other.id) && other.requires.includes(c.id))).map(later =>
            <small key={later.id}>　→ 第 {later.order + 1} 段依赖</small>)}</p>))}
      {stale && <p role="status">提案已失效，请等待同步。</p>}
      <div className="room-actions">
        <button className="primary" disabled={disabled || stale || proposal.acked_actor_ids.includes(access.actor_id)}
          onClick={() => dispatch('proposal.approve', { proposal_id: proposal.id })}>主持确认</button>
        <button disabled={disabled || stale} onClick={() => dispatch('proposal.reject',
          { proposal_id: proposal.id, reason: '主持拒绝提案' })}>拒绝</button>
        <button disabled={disabled || stale} onClick={() => dispatch('proposal.withdraw',
          { proposal_id: proposal.id, reason: '主持撤回提案' })}>撤回</button>
      </div>
  </section>;
}

export default function HostActions({ state, plan, access, disabled, dispatch }: Props) {
  const [audience, setAudience] = useState('DISPLAY');
  const [invite, setInvite] = useState<{ code: string; expires_at: string }>();
  const [budgets, setBudgets] = useState<Record<string, number>>({});
  const [choices, setChoices] = useState<Record<string, string>>({});
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const proposal = state.proposal;
  const pending = proposal && (proposal.status === 'PENDING' || proposal.status === 'PARTIALLY_ACKED');
  const active = !['ENDED', 'ABORTED'].includes(state.phase);
  const cursor = plan.segments.find(s => s.id === state.cursor)?.order ?? -1;
  const editable = plan.segments.filter(s => s.order > cursor && !state.started_segments.includes(s.id)
    && s.variants.filter(v => v.status === 'APPROVED').length > 1);
  useEffect(() => {
    setChoices({});
    setBudgets({});
  }, [proposal?.id, proposal?.status]);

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
      {pending && <p role="status">提案待确认，请回到上方查看。</p>}
      <form onSubmit={event => {
        event.preventDefault();
        setError('');
        const budget_ms = Object.fromEntries(plan.members.map(item => [item.id, budgets[item.id] ?? state.budget_ms[item.id]]));
        const reserve_ms = plan.total_ms - Object.values(budget_ms).reduce((sum, amount) => sum + amount, 0);
        if (reserve_ms < 0) {
          setError('成员预算合计超过团队总时长。');
          return;
        }
        const selected_variants = { ...state.selected_variants };
        for (const segment of editable) {
          if (choices[segment.id]) selected_variants[segment.id] = choices[segment.id];
        }
        const changed = editable.some(s => selected_variants[s.id] !== state.selected_variants[s.id]);
        void dispatch('proposal.create', { kind: 'MANUAL_BUDGET', budget_ms, reserve_ms, selected_variants,
          reason: changed ? '主持手动选择已审核稿件，实际用时待验证' : '主持提交的预算调整' });
      }}>
        {editable.length > 0 && <p className="muted">可同时选择未开始段落的已审核稿。手动提案不预测节约时间。</p>}
        {editable.map(segment => {
          const variants = segment.variants.filter(v => v.status === 'APPROVED');
          return <label key={segment.id} className="field">第 {segment.order + 1} 段 · {plan.members.find(m => m.id === segment.speaker_id)?.display_name}
            <select disabled={disabled || !!pending} value={choices[segment.id] ?? state.selected_variants[segment.id]}
              onChange={event => setChoices({ ...choices, [segment.id]: event.target.value })}>
              {variants.map((v, i) => <option key={v.id} value={v.id}>
                {({ full: '完整稿', short: '精简稿', minimal: '极简稿', skip: '跳过' })[v.kind]}
                {variants.filter(other => other.kind === v.kind).length > 1 ? ' ' + (i + 1) : ''}
                {state.selected_variants[segment.id] === v.id ? '（现行）' : ''}
              </option>)}
            </select>
          </label>;
        })}
        {plan.members.map(item => <label className="field" key={item.id}>{item.display_name}（秒）
          <input type="number" min="0" step="0.001" required value={(budgets[item.id] ?? state.budget_ms[item.id]) / 1000}
            onChange={event => {
              const value = Math.round(Number(event.currentTarget.value) * 1000);
              setBudgets(previous => ({ ...previous, [item.id]: value }));
            }} />
        </label>)}
        <button disabled={disabled || !!pending}>提交预算提案</button>
      </form>
    </details>}
    {error && <p className="alert" role="alert">{error}</p>}
  </div>;
}
