import { lazy, useCallback, useEffect, useRef, useState } from 'react';
import type {
  EventEnvelope, PlanRevision, ReplayBundle, RoleToken, SessionSnapshot,
} from '../../../../packages/contracts/types';
import { api, formatClock, message } from './api';
import { ExperienceSlot } from './ExperienceSlot';
import { audioTracks } from './replayMedia';
import { TEST_AUDIO_SOURCE } from './audioFile';

const ReplayStudio = lazy(() => import('../enhanced/ReplayStudio'));
const ComparisonPanel = lazy(() => import('../enhanced/ComparisonStudio'));

const labels: Record<EventEnvelope['type'], string> = {
  'session.created': '创建会话', 'session.phase': '演讲阶段', 'speaker.changed': '发言人交接',
  'identity.changed': '身份线索', 'cursor.changed': '段落定位', 'coverage.changed': '论点核对', 'slide.changed': '公开翻页',
  'proposal.changed': '预算提案', 'schedule.applied': '应用调整', 'speech.final': '语音', 'audio.gap': '音频缺口',
  'asr.changed': '识别状态', 'session.recovered': '会话恢复', 'tracking.changed': '跟稿状态',
  'audio.consent_changed': '采音同意', 'privacy.redacted': '删除原始记录',
  'feedback.added': '观众反馈', 'speaker.requested': '申请发言', 'eta.updated': '更新预计时间',
};
const phases = { DRAFT: '草稿', READY: '准备', RUNNING: '开始或继续', PAUSED: '暂停', ENDED: '结束', ABORTED: '中止' };

export function History({ access }: { access: RoleToken }) {
  const [rooms, setRooms] = useState<SessionSnapshot[]>([]);
  const [notice, setNotice] = useState('正在载入会话…');
  useEffect(() => {
    api<SessionSnapshot[]>('/sessions', access.token).then(items => {
      setRooms(items);
      setNotice(items.length ? '' : '暂无演讲历史');
    }).catch(reason => setNotice(message(reason)));
  }, [access.token]);
  return <main className="room-shell room-dark"><div className="room-title"><h1>演讲会话</h1></div>
    {notice && <p role="status">{notice}</p>}
    <div className="segment-list">{rooms.map(state => <a className="room-panel history-row" key={state.session_id}
      href={'/sessions/' + state.session_id + (['ENDED', 'ABORTED'].includes(state.phase) ? '/replay' : '/host')}>
      <span>{state.mode === 'LIVE' ? '正式演讲' : '团队排练'} {state.source === 'SIMULATION' && '· SIMULATION'}</span>
      <span>{formatClock(state.elapsed_ms)} · {phases[state.phase]}</span></a>)}</div>
  </main>;
}

export default function Replay({ id, access }: { id: string; access: RoleToken }) {
  const [bundle, setBundle] = useState<ReplayBundle>();
  const [notice, setNotice] = useState('');
  const [recording, setRecording] = useState<{ url: string; start: number }>();
  const [activeEvent, setActiveEvent] = useState<EventEnvelope>();
  const [filter, setFilter] = useState('all');
  const mediaRequest = useRef(0);
  const [deleting, setDeleting] = useState(false);
  const path = '/sessions/' + id;
  const getReplay = useCallback((key: string) =>
    api<ReplayBundle>('/sessions/' + key + '/replay', access.token), [access.token]);
  const choices = useCallback(async () => {
    if (!bundle) return [];
    const [plans, rooms] = await Promise.all([
      api<PlanRevision[]>('/projects/' + bundle.plan.project_id + '/plans', access.token),
      api<SessionSnapshot[]>('/sessions', access.token),
    ]);
    const revisions = new Map(plans.map(plan => [plan.id, plan.revision]));
    return rooms.filter(room => room.session_id !== id && room.phase === 'ENDED' &&
      room.source === bundle.source && room.mode === 'REHEARSAL' && revisions.has(room.plan_rev))
      .map(room => {
        const required = bundle.plan.claims.filter(c => c.mandatory);
        const unverified = required.filter(c => room.coverage[c.id]?.status !== 'COVERED').length;
        const summary = room.plan_rev === bundle.plan.id
          ? '同版 · 超时 ' + formatClock(room.elapsed_ms - bundle.plan.total_ms) +
            (required.length ? ' · 必讲待核对 ' + unverified : '')
          : '修订 ' + revisions.get(room.plan_rev) + ' · 需核对映射';
        return { id: room.session_id, label: summary + ' · 用时 ' +
          formatClock(room.elapsed_ms) + ' · ' + room.session_id.slice(0, 8) };
      });
  }, [bundle, access.token, id]);
  function locate(event: EventEnvelope) {
    setFilter('all');
    setActiveEvent(event);
    requestAnimationFrame(() => {
      const row = document.getElementById('event-' + event.seq);
      row?.scrollIntoView({ block: 'center' });
      row?.querySelector('button')?.focus({ preventScroll: true });
    });
  }
  const load = () => {
    getReplay(id).then(next => {
      setBundle(next);
      const target = next.events.find(item => location.hash === '#event-' + item.seq);
      if (target) locate(target);
    }).catch(reason => setNotice(message(reason)));
  };
  useEffect(load, [id, access.token]);
  useEffect(() => () => { mediaRequest.current++; }, []);
  useEffect(() => () => { if (recording) URL.revokeObjectURL(recording.url); }, [recording]);

  async function getBlob(relative: string) {
    const response = await fetch('/api/v1' + path + relative, {
      headers: { Authorization: 'Bearer ' + access.token }, cache: 'no-store',
    });
    if (!response.ok) throw new Error('无法读取本次复盘数据。');
    return response.blob();
  }

  async function play(asset: string, seconds = 0) {
    if (deleting) return;
    const request = ++mediaRequest.current;
    setRecording(undefined);
    setNotice('');
    try {
      const file = await getBlob('/media/' + encodeURIComponent(asset));
      if (request !== mediaRequest.current) return;
      const url = URL.createObjectURL(file);
      setRecording({ url, start: seconds });
      requestAnimationFrame(() => document.getElementById('replay-player')?.focus());
    } catch (reason) {
      if (request === mediaRequest.current) setNotice(message(reason));
    }
  }

  async function exportReport(format: 'redacted' | 'text') {
    try {
      const file = await getBlob('/replay?format=' + format);
      const url = URL.createObjectURL(file);
      const link = document.createElement('a');
      link.href = url;
      link.download = format === 'redacted' ? 'rehearsal-report.json' : 'rehearsal-report.txt';
      link.click();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (reason) { setNotice(message(reason)); }
  }

  if (!bundle) return <main className="room-shell room-dark"><p role="status">{notice || '正在构建事件时间线…'}</p></main>;
  const { plan, events } = bundle;
  const media = audioTracks(bundle);
  function listen(time: number) {
    const asset = media.find(item => item.available && item.start_ms <= time && time < item.end_ms);
    if (asset) void play(asset.id, (time - asset.start_ms) / 1000);
  }
  const title = (key: string | null) => plan.members.find(item => item.id === key)?.display_name ?? '未确认';
  const end = events.at(-1)?.clock;
  const statuses = new Map<string, string>();
  const lastCoverage = new Map<string, string>();
  const spoken = new Map<string | null, number>();
  const transcriptions = new Map<string, EventEnvelope>();
  const seen = new Map<string, Set<string>>();
  let duplicateCoverage = 0;
  for (const event of events) {
    if (event.type === 'coverage.changed') {
      const { claim_id, record } = event.payload;
      const cited = seen.get(claim_id) ?? new Set<string>();
      const ids = record.evidence_chunk_ids.filter(key => transcriptions.has(key));
      if (statuses.get(claim_id) === 'COVERED' && record.status === 'COVERED' && ids.some(key => !cited.has(key))) {
        duplicateCoverage++;
      }
      ids.forEach(key => cited.add(key));
      seen.set(claim_id, cited);
      statuses.set(claim_id, record.status);
      lastCoverage.set(claim_id, record.status !== 'COVERED' ? '待核对' :
        record.actor_id ? '人工确认' : ids.length ? '自动覆盖' : '缺少转录证据');
    }
    if (event.type === 'speech.final') {
      const { chunk, confirmed_speaker } = event.payload;
      spoken.set(confirmed_speaker, (spoken.get(confirmed_speaker) ?? 0) + chunk.active_speech_ms);
      transcriptions.set(chunk.chunk_id, event);
    }
  }
  const mandatory = plan.claims.filter(claim => claim.mandatory);
  const covered = mandatory.filter(claim => statuses.get(claim.id) === 'COVERED').length;
  const unresolved = mandatory.find(claim => statuses.get(claim.id) !== 'COVERED');
  const decision = events.find(event => event.type === 'schedule.applied' ||
    (event.type === 'proposal.changed' && event.payload.proposal.status === 'REJECTED'));
  const firstProposal = events.find(event => event.type === 'proposal.changed');
  const timeline = events.filter(event => filter === 'all' ||
    (filter === 'speech' ? event.type === 'speech.final' :
      ['coverage.changed', 'proposal.changed', 'schedule.applied', 'audio.gap'].includes(event.type)));

  function description(event: EventEnvelope) {
    switch (event.type) {
      case 'session.phase': return phases[event.payload.phase];
      case 'feedback.added': return event.payload.text;
      case 'speaker.requested': return title(event.payload.speaker_id);
      case 'eta.updated': {
        const team = event.payload.estimates.find(item => item.member_id === null);
        return team && team.confidence !== 'LOW' ? formatClock(team.low_ms) + '–' + formatClock(team.high_ms) : '样本不足';
      }
      case 'speech.final': return (event.payload.chunk.source_id === TEST_AUDIO_SOURCE ? '测试音频文件' :
        title(event.payload.confirmed_speaker)) + ' · ' + event.payload.chunk.text;
      case 'speaker.changed': return title(event.payload.speaker_id) + ' · ' + event.payload.reason;
      case 'coverage.changed': return (plan.claims.find(claim => claim.id === event.payload.claim_id)?.text ?? '') +
        ' · ' + ({ COVERED: '已讲', UNSEEN: '未讲', UNCERTAIN: '存疑', PARTIAL: '部分' })[event.payload.record.status];
      case 'proposal.changed':
      case 'schedule.applied': return event.payload.proposal.explanation;
      case 'cursor.changed': return '第 ' + ((plan.segments.find(item => item.id === event.payload.segment_id)?.order ?? 0) + 1) + ' 段';
      case 'audio.gap':
      case 'tracking.changed':
      case 'asr.changed':
      case 'session.recovered':
      case 'privacy.redacted': return event.payload.reason;
      default: return '';
    }
  }

  return <main className="room-shell room-dark">
    <nav className="room-breadcrumb"><a href="/sessions">演讲会话</a><span>›</span><span>复盘</span></nav>
    <div className="room-title"><div><h1>演讲复盘</h1><p>讲稿修订 {plan.revision}</p></div>
      <button onClick={() => exportReport('redacted')}>导出脱敏 JSON</button></div>
    {bundle.source === 'SIMULATION' && <p className="alert">SIMULATION</p>}
    {notice && <p className="alert" role="alert">{notice}</p>}
    <div className="replay-metrics">
      <section className="room-panel"><h2>实际用时</h2><output>{formatClock(end?.elapsed_ms ?? 0)}</output></section>
      <section className="room-panel"><h2>超时</h2><output>{formatClock((end?.elapsed_ms ?? 0) - plan.total_ms)}</output></section>
      <section className="room-panel"><h2>必讲覆盖</h2><output>{mandatory.length ? covered + ' / ' + mandatory.length : '—'}</output></section>
    </div>
    <section className="team-brief">
      <div className="brief-head"><strong>下一轮建议</strong>
        <a href={'/projects/' + plan.project_id}>回到工作台再练</a></div>
      <p>{unresolved ? '先核对「' + unresolved.text + '」是否讲到，记录不足不能判定漏讲。'
        : (end?.elapsed_ms ?? 0) > plan.total_ms ? '实际用时超过预算。优先复查例子和过渡句，保留必讲论点。'
        : '用同一版本再练一次，对照实际用时与必讲记录。'}</p>
      {mandatory.length > 0 && <small>{['人工确认', '自动覆盖', '缺少转录证据', '待核对'].map(label =>
        label + ' ' + mandatory.filter(c => (lastCoverage.get(c.id) ?? '待核对') === label).length).join(' · ')}</small>}
      {firstProposal && <div className="room-actions">
        <button onClick={() => locate(firstProposal)}>首次提案 · {formatClock(firstProposal.t_session_ms)}</button>
        {decision && <button onClick={() => locate(decision)}>
          {decision.type === 'schedule.applied' ? '首次应用' : '首次拒绝'} · {formatClock(decision.t_session_ms)}</button>}
      </div>}
    </section>
    <ExperienceSlot flag="ENABLE_C_REPLAY_STUDIO">
      <ReplayStudio bundle={bundle} locate={locate} listen={listen} />
    </ExperienceSlot>
    {events[0]?.type === 'session.created' && events[0].payload.snapshot.mode === 'REHEARSAL' &&
      events.some(event => event.type === 'session.phase' && event.payload.phase === 'ENDED') &&
      <ExperienceSlot flag="ENABLE_C_COMPARISON">
        <ComparisonPanel bundle={bundle} choices={choices} load={getReplay} locate={locate} />
      </ExperienceSlot>}
    <div className="room-grid">
      <section className="room-panel">
        <div className="panel-heading"><h2>事件时间线</h2>
          <select aria-label="筛选时间线" value={filter} onChange={event => setFilter(event.target.value)}>
            <option value="all">全部</option><option value="speech">语音</option><option value="decisions">干预与覆盖</option>
          </select></div>
        <ol className="replay-events">{timeline.map(event => <li key={event.seq} id={'event-' + event.seq}>
          <button className="replay-row" aria-pressed={activeEvent?.seq === event.seq} onClick={() => {
            setActiveEvent(event);
            const time = event.type === 'speech.final' ? event.payload.chunk.start_ms : event.t_session_ms;
            listen(time);
          }}>
            <time>{formatClock(event.t_session_ms)}</time><span><strong>{labels[event.type]}</strong>
              <span>{description(event)}</span></span>
          </button>
          {event.type === 'coverage.changed' && event.payload.record.evidence_chunk_ids.length > 0 && <div className="evidence-links">
            {event.payload.record.evidence_chunk_ids.map(key => {
              const evidence = transcriptions.get(key);
              return evidence && <a key={key} href={'#event-' + evidence.seq} onClick={() => {
                locate(evidence);
              }}>证据 {formatClock(evidence.t_session_ms)}</a>;
            })}
          </div>}
        </li>)}</ol>
      </section>
      <div className="replay-side">
        <section className="room-panel"><div className="panel-heading"><h2>成员用时</h2><span>发言 / 预算扣时</span></div>
          <ul className="budget-list">{plan.members.map(member => <li key={member.id}>
            <span>{member.display_name}</span><span>{formatClock(spoken.get(member.id) ?? 0)} /
              {' '}{formatClock(end?.used_ms[member.id] ?? 0)}</span>
          </li>)}</ul>
          {!!spoken.get(null) && <p className="muted">未知身份语音 {formatClock(spoken.get(null) ?? 0)}</p>}
        </section>
        <section className="room-panel"><h2>漏讲或存疑</h2>
          <ul className="budget-list">{mandatory.filter(claim => statuses.get(claim.id) !== 'COVERED').map(claim =>
            <li key={claim.id}>{claim.text}{statuses.get(claim.id) === 'UNCERTAIN' ? ' · 存疑' : ''}</li>)}</ul>
          {covered === mandatory.length && <p className="muted">{mandatory.length ? '必讲点均有覆盖记录' : '本轮未设置必讲点'}</p>}
          {duplicateCoverage > 0 && <p className="muted">重复确认 {duplicateCoverage} 次</p>}
        </section>
        <section className="room-panel"><h2>原始录音</h2>
          {recording && <audio controls id="replay-player" tabIndex={0} src={recording.url + '#t=' + recording.start} />}
          {media.length === 0 ? <p className="muted">{bundle.redacted ? '录音已删除' : '本次未保存录音'}</p> :
            <><div className="room-actions">{media.map(item => <button key={item.id} disabled={!item.available}
              onClick={() => play(item.id)}>回听 {formatClock(item.start_ms)}</button>)}</div>
            <button disabled={deleting} onClick={async () => {
              if (!window.confirm('确认删除本会话的原始录音？')) return;
              mediaRequest.current++;
              setDeleting(true);
              setRecording(undefined);
              try {
                await api(path + '/media', access.token, { confirmed: true }, 'DELETE');
                setBundle({ ...bundle, media: [], redacted: true });
                load();
              } catch (reason) { setNotice(message(reason)); } finally { setDeleting(false); }
            }}>删除录音</button></>}
        </section>
        <button onClick={() => exportReport('text')}>导出脱敏文本</button>
      </div>
    </div>
  </main>;
}
