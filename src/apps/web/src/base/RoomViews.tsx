import { type FormEvent, useState } from 'react';
import type { Command, CommandResult, MemberView, PublicView, RoleToken } from '../../../../packages/contracts/types';
import { api, formatClock, message, uid } from './api';
import { phaseLabel, useRoom } from './connection';

export function JoinRoom({ onJoin }: { onJoin: (room: string, access: RoleToken) => void }) {
  const [params] = useState(() => new URLSearchParams(location.hash.slice(1)));
  const [room, setRoom] = useState(params.get('room') ?? '');
  const [code, setCode] = useState(params.get('code') ?? '');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    const id = room.trim();
    if (!/^[A-Za-z0-9_.:-]{1,80}$/.test(id)) {
      setError('请输入有效的房间编号。');
      return;
    }
    setBusy(true);
    setError('');
    try {
      const access = await api<RoleToken>('/sessions/' + encodeURIComponent(id) + '/join', undefined,
        { code: code.trim() });
      onJoin(id, access);
    } catch (reason) {
      setError(message(reason));
      setBusy(false);
    }
  }

  return <main className="entry">
    <div className="entry-copy"><h1>加入排练</h1><p>使用主持人给你的邀请链接或一次性邀请码。</p></div>
    <form className="entry-form" onSubmit={submit}>
      <h2>房间凭据</h2>
      <label className="field">房间编号<input required value={room} onChange={e => setRoom(e.target.value)} /></label>
      <label className="field">邀请码<input required value={code} onChange={e => setCode(e.target.value)} /></label>
      <button className="primary" disabled={busy}>加入房间</button>
      {error && <p className="alert" role="alert">{error}</p>}
    </form>
  </main>;
}

export function MemberRoom({ id, access }: { id: string; access: RoleToken }) {
  const { state, status, elapsed, error, refresh } = useRoom<MemberView>(id, access);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState('');
  if (!state) return <main className="room-shell room-dark"><p role="status">{error || '正在连接成员端…'}</p></main>;
  const mine = state.active_speaker === state.member_id;
  const segment = state.own_segments.find(item => item.id === state.cursor);
  const selected = (item: MemberView['own_segments'][number]) =>
    item.variants.find(variant => variant.id === state.own_selected_variants[item.id]);
  const proposal = state.proposal;
  const live = state.phase === 'RUNNING';
  const online = status === 'ONLINE';
  const ownTime = state.used_ms + (mine && live ? Math.max(0, elapsed - state.elapsed_ms) : 0);
  const openProposal = proposal && ['PENDING', 'PARTIALLY_ACKED'].includes(proposal.status);
  async function dispatch(action: Command['action'], payload: Command['payload']) {
    if (!state || busy || !online) return;
    setBusy(true);
    setNotice('');
    try {
      await api<CommandResult>('/sessions/' + id + '/commands', access.token, {
        session_id: id, command_id: uid(), actor_id: access.actor_id,
        expected_state_rev: state.state_rev, action, payload,
      });
      await refresh();
    } catch (reason) {
      setNotice(message(reason));
    } finally {
      setBusy(false);
    }
  }
  return <main className="room-shell room-dark">
    <div className="room-title"><div><h1>成员提词</h1><p>{mine ? '轮到你发言' : phaseLabel[state.phase]}</p></div>
      <div className="status-pill" data-connected={online}>{online ? '已同步' : '离线估计'}</div></div>
    {state.source === 'SIMULATION' && <p className="alert">SIMULATION</p>}
    {(error || notice) && <p className="alert" role="alert">{notice || error}</p>}
    <div className="room-grid">
      <section className="room-panel">
        <div className="panel-heading"><h2>{segment ? '当前段落' : '我的讲稿'}</h2></div>
        {(segment ? [segment] : state.own_segments).map(item => <div className="script-text" key={item.id}>
          {selected(item)?.blocks.map(block => <div className="script-block" key={block.id}>{block.text}</div>)}
        </div>)}
        {!mine && (live || state.phase === 'PAUSED') && <button disabled={busy || !online}
          onClick={() => dispatch('speaker.request', { speaker_id: state.member_id, reason: '成员已准备发言' })}>申请发言</button>}
      </section>
      <section className="room-panel clock-panel">
        <div className="panel-heading"><h2>我的剩余预算</h2><span>{formatClock(state.budget_ms)} 总预算</span></div>
        <output className="room-clock">{formatClock(state.budget_ms - ownTime)}</output>
        {!mine && state.entry_eta_ms !== null && <p className="muted">预计 {formatClock(state.entry_eta_ms)} 后登场</p>}
        {state.eta && <p className="muted">预计需时 {formatClock(state.eta.low_ms)}–{formatClock(state.eta.high_ms)}</p>}
        {openProposal && <div className="proposal-card">
          <h3>请确认我的调整</h3>
          <p>{formatClock(state.budget_ms)} → {formatClock(proposal.own_budget_ms)}</p>
          {state.own_segments.filter(item => state.own_selected_variants[item.id] !== proposal.own_selected_variants[item.id]).map(item => {
            const variant = item.variants.find(part => part.id === proposal.own_selected_variants[item.id]);
            return <details key={item.id}><summary>查看第 {item.order + 1} 段新稿</summary>
              <p>当前：{selected(item)?.blocks.map(block => block.text).join(' ')}</p>
              <p>调整后：{variant?.blocks.map(block => block.text).join(' ') || '跳过此段'}</p>
            </details>;
          })}
          <div className="room-actions">
            <button className="primary" disabled={!online || busy || proposal.own_ack}
              onClick={() => dispatch('proposal.approve', { proposal_id: proposal.id })}>{proposal.own_ack ? '已确认' : '确认调整'}</button>
            <button disabled={!online || busy} onClick={() => dispatch('proposal.reject',
              { proposal_id: proposal.id, reason: '成员拒绝调整' })}>拒绝</button>
          </div>
        </div>}
      </section>
    </div>
  </main>;
}

export function DisplayRoom({ id, access }: { id: string; access: RoleToken }) {
  const { state, status, elapsed, error } = useRoom<PublicView>(id, access);
  return <main className="display-screen">
    {state?.source === 'SIMULATION' && <p className="display-banner">SIMULATION</p>}
    {status !== 'ONLINE' && <p className="display-banner">{error || (state ? '连接中断 · 离线估计' : '正在连接投影…')}</p>}
    <div className="display-slide">
      <h1>{state?.public_slide || (state?.phase === 'ENDED' ? '演讲已结束' : '演讲投影')}</h1>
      {state?.public_caption && <p>{state.public_caption}</p>}
    </div>
    {state && state.elapsed_ms !== null && <output className="display-clock">{formatClock(elapsed)}</output>}
  </main>;
}
