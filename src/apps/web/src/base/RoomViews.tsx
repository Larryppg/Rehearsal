import { type FormEvent, lazy, useLayoutEffect, useState } from 'react';
import type { Command, CommandResult, MemberView, PublicView, RoleToken } from '../../../../packages/contracts/types';
import { api, formatClock, message, uid } from './api';
import { phaseLabel, useRoom } from './connection';
import { Cue, ScriptChange } from './TeamBrief';
import { ExperienceSlot } from './ExperienceSlot';
import { DeviceAudio } from './DeviceAudio';
import { Header } from './brand';

const Console = lazy(() => import('../enhanced/Console'));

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

export function MemberSeats({ id, access }: {id:string; access:RoleToken}) {
  const [roles, setRoles] = useState([access]);
  const [selected, select] = useState(access);
  const [speaker, update] = useState<string|null>(null);
  const [code, setCode] = useState('');
  const [error, warn] = useState('');
  const [busy, wait] = useState(false);
  const [open, toggle] = useState(false);
  async function add(e:FormEvent) {
    e.preventDefault();
    wait(true); warn('');
    try {
      const token = await api<RoleToken>('/sessions/'+id+'/join', undefined, {code:code.trim()});
      setRoles(old => [...old.filter(r => r.actor_id !== token.actor_id),token]);
      setCode(''); select(token); toggle(false);
    } catch (e) { warn(message(e)); } finally { wait(false); }
  }
  return <>
    <Header><button aria-expanded={open} onClick={()=>toggle(!open)}>切换角色</button></Header>
    {open && <nav className="role-rail" aria-label="已授权角色">
      {roles.map((r,i)=><button key={r.actor_id} aria-pressed={selected === r} onClick={()=>{
        select(r); toggle(false);
      }}>{r.role==='MEMBER'?'讲者席':'投影预览'} {i+1}</button>)}
      <form onSubmit={add}><input type="password" aria-label="新角色邀请码" required placeholder="本房间一次性邀请码"
        value={code} onChange={e => setCode(e.target.value)}/><button disabled={busy}>加入并切换</button></form>
      {error && <span role="alert">{error}</span>}
    </nav>}
    <DeviceAudio speaker={speaker} name={'讲者席 '+(roles.indexOf(selected)+1)} running={!!speaker}/>
    {selected.role==='MEMBER' ? <MemberRoom key={selected.token} id={id} access={selected} onSpeaking={update}/> :
      <DisplayRoom key={selected.token} id={id} access={selected}/>}
  </>;
}

export function MemberRoom({ id, access, onSpeaking }: { id: string; access: RoleToken; onSpeaking?:(id:string|null)=>void }) {
  const { state, status, elapsed, error, refresh } = useRoom<MemberView>(id, access);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState('');
  const speaking = status === 'ONLINE' && state?.phase === 'RUNNING' && state.active_speaker === state.member_id
    ? state.member_id : null;
  useLayoutEffect(() => {
    onSpeaking?.(speaking);
    return () => onSpeaking?.(null);
  }, [speaking, onSpeaking]);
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
  const stale = !!proposal && (proposal.expires_ms <= elapsed || proposal.basis_state_rev !== state.state_rev);
  const baseline = <div className="room-grid member-grid">
      <section className="room-panel">
        <div className="panel-heading"><h2>{segment ? '当前段落' : '我的讲稿'}</h2></div>
        {mine && segment && live && <Cue variant={selected(segment)}/>}
        {(segment ? [segment] : state.own_segments).map(item => <div className="script-text" key={item.id}>
          {selected(item)?.blocks.map(block => <div className="script-block" key={block.id}>{block.text}</div>)}
        </div>)}
        {!mine && (live || state.phase === 'PAUSED') && <button disabled={busy || !online}
          onClick={() => dispatch('speaker.request', { speaker_id: state.member_id, reason: '成员已准备发言' })}>申请发言</button>}
      </section>
      <section className="room-panel clock-panel">
        {mine && live && online && state.identity_state === 'ACTIVE' && <p>轮到你发言</p>}
        <div className="panel-heading"><h2>我的剩余预算</h2><span>{formatClock(state.budget_ms)} 总预算</span></div>
        <output className="room-clock">{formatClock(state.budget_ms - ownTime)}</output>
        {!mine && live && <p className="entry-clock">预计上台 · {online && state.entry_eta_ms != null
          ? '约 ' + formatClock(state.entry_eta_ms) + ' 后（按讲稿）' : '等待同步或主持提示'}</p>}
        {online && state.eta && <p className="muted">{state.eta.confidence === 'LOW' || state.eta.basis_state_rev !== state.state_rev
          ? '语速样本不足或估计待更新'
          : <>预计需时 {formatClock(state.eta.low_ms)}–{formatClock(state.eta.high_ms)}</>}</p>}
        {openProposal && <div className="proposal-card">
          <div className="panel-heading"><h3>请确认我的调整</h3>
            {!stale && online && !proposal.own_ack && <span>还可确认 {Math.ceil((proposal.expires_ms - elapsed) / 1000)} 秒</span>}
          </div>
          <strong className="budget-change">{formatClock(state.budget_ms)} → {formatClock(proposal.own_budget_ms)}</strong>
          {state.own_segments.filter(item => state.own_selected_variants[item.id] !== proposal.own_selected_variants[item.id]).map(item => {
            const variant = item.variants.find(part => part.id === proposal.own_selected_variants[item.id]);
            return <div key={item.id}>
              <ScriptChange before={selected(item)} after={variant} />
              <details><summary>查看第 {item.order + 1} 段新稿</summary>
              <p>当前：{selected(item)?.blocks.map(block => block.text).join(' ')}</p>
              {selected(item)?.transition && <p>当前过渡语：{selected(item)?.transition}</p>}
              <p>调整后：{variant ? variant.blocks.map(block => block.text).join(' ') || '跳过此段' : '稿件不可用'}</p>
              {variant?.transition && <p>调整后过渡语：{variant.transition}</p>}
            </details></div>;
          })}
          <p role="status">{!online ? '连接中断，请重连后核对' : stale ? '调整已失效，请等待同步' :
            proposal.own_ack ? '等待其他人确认，继续用原稿' : '主持和受影响成员确认并同步后才换稿'}</p>
          <div className="room-actions">
            <button className="primary" disabled={stale || !online || busy || proposal.own_ack}
              onClick={() => dispatch('proposal.approve', { proposal_id: proposal.id })}>{proposal.own_ack ? '已确认' : '确认调整'}</button>
            <button disabled={stale || !online || busy} onClick={() => dispatch('proposal.reject',
              { proposal_id: proposal.id, reason: '成员拒绝调整' })}>拒绝 · 保留原稿</button>
          </div>
        </div>}
      </section>
    </div>;

  return <main className="room-shell room-dark">
    <div className="room-title"><div><h1>成员提词</h1><p>{phaseLabel[state.phase]}</p></div>
      <div className="status-pill" data-connected={online}>{online ? '已同步' : '离线估计'}</div></div>
    {state.source === 'SIMULATION' && <p className="alert">SIMULATION</p>}
    {(error || notice) && <p className="alert" role="alert">{notice || error}</p>}
    <ExperienceSlot flag="ENABLE_C_ENHANCED_CONSOLE" fallback={baseline}>
      <Console role="member" state={state} elapsed={elapsed} online={online} busy={busy} dispatch={dispatch} />
    </ExperienceSlot>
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
