import { lazy, useEffect, useRef, useState } from 'react';
import type {
  Command, CommandResult, PlanRevision, RoleToken, SessionSnapshot,
} from '../../../../packages/contracts/types';
import { api, formatClock, message, uid } from './api';
import { phaseLabel, useRoom } from './connection';
import HostActions, { BaseProposal } from './HostActions';
import AudioPanel, { type AudioControls } from './AudioPanel';
import { ExperienceSlot } from './ExperienceSlot';
import { TeamBrief } from './TeamBrief';
import { StageRoom, isPitch } from './Stage';
import { RoleDeck } from './RoleDeck';

const Console = lazy(() => import('../enhanced/Console'));

export default function HostRoom({ id, access, quick = false }: { id: string; access: RoleToken; quick?: boolean }) {
  const { state, status, error, elapsed, refresh, preview, lastFinal, scheduleNotice } = useRoom<SessionSnapshot>(id, access);
  const [plan, setPlan] = useState<PlanRevision>();
  const [project, setProject] = useState<string>();
  const [selected, setSelected] = useState('');
  const [notice, setNotice] = useState('');
  const [busy, setBusy] = useState(false);
  const audioControls = useRef<AudioControls>(null);
  const path = '/sessions/' + id;
  const connected = status === 'ONLINE';
  useEffect(() => {
    if (!state?.plan_rev) return;
    api<PlanRevision>('/plans/' + state.plan_rev, access.token)
      .then(next => {
        setPlan(next);
        setSelected(next.segments[0].id);
        setProject(next.project_id);
      })
      .catch(error => setNotice(message(error)));
  }, [state?.plan_rev, access.token]);

  async function dispatch(action: Command['action'], payload: Command['payload'] = {}) {
    if (!state || busy || !connected) return;
    setBusy(true);
    setNotice('');
    try {
      let basis = state;
      if (action === 'session.end' || action === 'session.pause' || action === 'session.abort' || action === 'speaker.set') {
        await audioControls.current?.flush();
        basis = await api<SessionSnapshot>(path + '/snapshot', access.token);
      }
      await api<CommandResult>(path + '/commands', access.token, {
        command_id: uid(), session_id: id, actor_id: access.actor_id,
        expected_state_rev: basis.state_rev, action, payload,
      });
    } catch (error) {
      setNotice(message(error));
    } finally {
      await refresh();
      setBusy(false);
    }
  }

  if (!state || !plan) return <main className="room-shell"><p role="status">{notice || error || '正在载入会话…'}</p></main>;

  const current = plan.segments.find(item => item.id === state.cursor);
  const startSegment = plan.segments.find(item => item.id === selected) ?? plan.segments[0];
  const currentVariant = current?.variants.find(item => item.id === state.selected_variants[current.id]);
  const running = state.phase === 'RUNNING';
  const paused = state.phase === 'PAUSED';
  const ended = state.phase === 'ENDED' || state.phase === 'ABORTED';
  const disabled = busy || !connected;
  const team = state.estimates.find(item => item.member_id === null);
  const uncertain = state.identity_state !== 'ACTIVE' || ['UNCERTAIN', 'OFF_SCRIPT'].includes(state.track_state);
  const estimateCurrent = team && connected && team.confidence !== 'LOW' && team.basis_state_rev === state.state_rev;
  const title = quick ? '快速试讲' : '主持控制台';
  const actions = { plan, state: { ...state, elapsed_ms: elapsed }, access, disabled, dispatch };
  const stage = !quick && location.search === '?stage' && isPitch(plan);
  const navigation = <>
    {!quick && <><h3>段落顺序</h3>
    <div className="segment-list">{plan.segments.map(segment => {
      const speaker = plan.members.find(member => member.id === segment.speaker_id)?.display_name;
      return <button key={segment.id} className={state.cursor === segment.id ? 'segment current' : 'segment'}
        disabled={disabled || ended} onClick={() => {
          setSelected(segment.id);
          if (running || paused) void dispatch('cursor.set', { segment_id: segment.id, reason: '主持手动选段' });
        }}
        aria-pressed={segment.id === (state.cursor ?? selected)}>
        <span>{String(segment.order + 1).padStart(2, '0')}</span> {speaker}
        <small>{segment.variants.find(item => item.kind === 'full')?.blocks[0]?.text.slice(0, 24)}</small>
      </button>;
    })}</div></>}
  </>;
  const controls = <>
    <div className="panel-heading"><h2>{quick ? '试讲计时' : '团队计时'}</h2><span>{formatClock(plan.total_ms)} 预算</span></div>
    <output className="room-clock" aria-label="演讲已用时间">{formatClock(elapsed)}</output>
    <div className="meter"><span style={{ width: Math.min(100, 100 * elapsed / plan.total_ms) + '%' }} /></div>
    <p className="muted">{elapsed > plan.total_ms ? '已超时 ' + formatClock(elapsed - plan.total_ms)
      : '剩余 ' + formatClock(plan.total_ms - elapsed)}</p>
    {team && !ended && (!quick || estimateCurrent) && <p className="muted">{estimateCurrent
      ? <>预计还需 {formatClock(team.low_ms)}–{formatClock(team.high_ms)}
        {' · '}{team.confidence === 'HIGH' ? '样本充分' : '样本已达基线'}</>
      : '语速样本不足或估计待更新'}</p>}
    {estimateCurrent && !ended && <p className="muted">当前估算语速
      {plan.language !== 'en' && ' · ' + Math.round(team.pace.zh) + ' 字/分'}
      {plan.language !== 'zh' && ' · ' + Math.round(team.pace.en) + ' 词/分'}</p>}
    {running && state.track_state !== 'MANUAL' && <p className="muted">
      {state.identity_state !== 'ACTIVE' ? '等待确认发言人' :
        ({ TRACKING: '自动跟稿中', UNCERTAIN: '定位不确定', OFF_SCRIPT: '暂未匹配讲稿', RECOVER: '已找回讲稿' })[state.track_state]}</p>}
    {running && state.track_state === 'MANUAL' && <p className="muted">手动模式 · 仅计时，未自动跟稿</p>}
    {scheduleNotice && running && connected && <p className="alert" role="status">上次调度 · {scheduleNotice}
      {scheduleNotice.includes('没有满足') && '。请保留必讲内容，人工核对后续预算。'}
      {scheduleNotice.includes('时间上限') && '。可稍后重新计算。'}</p>}
    <div className="room-actions">
      {state.phase === 'READY' && <button className="primary" disabled={disabled}
        onClick={() => dispatch('session.start', { speaker_id: startSegment.speaker_id, segment_id: startSegment.id })}>开始演讲</button>}
      {state.phase === 'READY' && <button disabled={disabled}
        onClick={() => { if (window.confirm('关闭这个尚未开始的房间？')) void dispatch('session.abort', { reason: '主持取消' }); }}>
        取消房间
      </button>}
      {running && <button className="primary" disabled={disabled} onClick={() => dispatch('session.pause')}>暂停</button>}
      {paused && <button className="primary" disabled={disabled} onClick={() => dispatch('session.resume')}>继续演讲</button>}
      {!quick && running && estimateCurrent && <button disabled={disabled || uncertain || state.asr_state !== 'STREAMING'}
        onClick={() => dispatch('schedule.request')}>重新计算调整</button>}
      {(running || paused) && <button disabled={disabled}
        onClick={() => { if (window.confirm(quick ? '结束本次试讲并保存复盘？' : '结束本次演讲并保存历史？')) void dispatch('session.end'); }}>
        {quick ? '结束试讲' : '结束演讲'}
      </button>}
    </div>
    {!quick && (running || paused) && <label className="field">当前发言人
      <select disabled={disabled} value={state.active_speaker ?? ''} onChange={event =>
        dispatch('speaker.set', { speaker_id: event.target.value, reason: '主持手动确认' })}>
        {plan.members.map(member => <option value={member.id} key={member.id}>{member.display_name}</option>)}
      </select>
    </label>}
  </>;
  const baseline = <>
    {!quick && !ended && <TeamBrief plan={plan} state={actions.state} online={connected} />}
    {!quick && <BaseProposal {...actions} />}
    <div className="room-grid">
      <section className="room-panel script-panel">
        {(lastFinal || preview) && <section className="transcript-preview">
          {lastFinal && <><h3>最近定稿</h3><p>{lastFinal}</p></>}
          {preview && running && connected && <><h3>临时识别 · 待确认</h3><p>{preview}</p></>}
        </section>}
        <div className="panel-heading"><h2>当前讲稿</h2>{!quick && <span>{current ? '段落 ' + (current.order + 1) : '待开始'}</span>}</div>
        {currentVariant ? <div className="script-text">{currentVariant.blocks.map(block =>
          <div key={block.id} className="script-block">{block.text}
            {block.claim_id && <button type="button" className="quiet" disabled={disabled || ended}
              onClick={() => dispatch('coverage.set', {
                claim_id: block.claim_id!, status: state.coverage[block.claim_id!]?.status === 'COVERED' ? 'UNSEEN' : 'COVERED',
                reason: '主持在控制台确认',
              })}>
              {state.coverage[block.claim_id]?.status === 'COVERED' ? '已讲 · 撤回' : '标为已讲'}
            </button>}
          </div>)}</div> : <p className="muted">选择起始段落后开始计时。</p>}
        {navigation}
      </section>
      <section className="room-panel clock-panel">
        {controls}
        {!quick && <><h3>成员用时</h3>
        <ul className="budget-list">{plan.members.map(member => <li key={member.id}>
          <span>{member.display_name}{state.active_speaker === member.id && <small>当前</small>}</span>
          <span>{formatClock(state.used_ms[member.id] + (running && state.active_speaker === member.id
            ? Math.max(0, elapsed - state.elapsed_ms) : 0))} / {formatClock(state.budget_ms[member.id])}</span>
        </li>)}</ul></>}
      </section>
    </div>
  </>;

  const hostView = stage ? <StageRoom {...actions} connected={connected} notice={notice || error} /> :
    <main className="room-shell room-dark">
    {!quick && <nav className="room-breadcrumb">
      <a href={'/projects/' + project}>讲稿工作台</a><span>›</span><span>{title}</span>
    </nav>}
    <div className="room-title">
      <div><h1>{title}</h1>{!quick && <p>{state.mode === 'LIVE' ? '正式演讲' : '团队排练'} · 修订 {plan.revision}</p>}</div>
      {ended && <a className="button primary" href={path + '/replay'}>查看复盘</a>}
      <div className="status-pill" data-connected={connected}>{connected ? '● ' + phaseLabel[state.phase] :
        '离线估计 · ' + phaseLabel[state.phase]}</div>
    </div>
    {state.source === 'SIMULATION' && <p className="alert">SIMULATION</p>}
    {(notice || error) && <p className="alert" role="alert">{notice || error}</p>}
    {quick ? baseline : <ExperienceSlot flag="ENABLE_C_ENHANCED_CONSOLE" fallback={baseline}>
      <Console role="host" state={state} plan={plan} elapsed={elapsed} online={connected} busy={busy}
        actorId={access.actor_id} dispatch={dispatch} navigation={navigation} controls={controls} />
    </ExperienceSlot>}
    {!ended && <div className="host-actions"><AudioPanel ref={audioControls} state={state} access={access} connected={connected}
      disabled={disabled} dispatch={dispatch} quick={quick} /></div>}
    {!quick && <HostActions {...actions} />}
  </main>;
  if (quick) return hostView;
  return <RoleDeck state={state} plan={plan} access={access} online={connected} disabled={disabled}
    onSwitch={async () => { await audioControls.current?.flush(); }}
    changeSpeaker={speaker_id => dispatch('speaker.set', {speaker_id, reason:'总控确认换人'})}>
    {hostView}
  </RoleDeck>;
}
