import { useEffect, useState } from 'react';
import type {
  EventEnvelope, ReplayBundle, RoleToken, SessionSnapshot,
} from '../../../../packages/contracts/types';
import { api, formatClock, message } from './api';
import { TEST_AUDIO_SOURCE } from './audioFile';

const labels: Record<string, string> = {
  'session.created': '创建会话', 'session.phase': '演讲阶段', 'speaker.changed': '发言人交接',
  'identity.changed': '身份线索', 'cursor.changed': '段落定位', 'coverage.changed': '论点核对', 'slide.changed': '公开翻页',
  'proposal.changed': '预算提案', 'schedule.applied': '应用调整', 'speech.final': '语音', 'audio.gap': '音频缺口',
  'asr.changed': '识别状态', 'session.recovered': '会话恢复', 'tracking.changed': '跟稿状态',
  'audio.consent_changed': '采音同意', 'privacy.redacted': '删除原始记录',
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
  const path = '/sessions/' + id;
  const load = () => {
    api<ReplayBundle>(path + '/replay', access.token).then(setBundle).catch(reason => setNotice(message(reason)));
  };
  useEffect(load, [id, access.token]);
  useEffect(() => () => { if (recording) URL.revokeObjectURL(recording.url); }, [recording]);

  async function getBlob(relative: string) {
    const response = await fetch('/api/v1' + path + relative, {
      headers: { Authorization: 'Bearer ' + access.token }, cache: 'no-store',
    });
    if (!response.ok) throw new Error('无法读取本次复盘数据。');
    return response.blob();
  }

  async function play(asset: string, seconds = 0) {
    try {
      const file = await getBlob('/media/' + asset);
      const url = URL.createObjectURL(file);
      setRecording({ url, start: seconds });
    } catch (reason) { setNotice(message(reason)); }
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
  const { plan, events, media } = bundle;
  const title = (key: string | null) => plan.members.find(item => item.id === key)?.display_name ?? '未确认';
  const end = events.at(-1)?.clock;
  const statuses = new Map<string, string>();
  const spoken = new Map<string | null, number>();
  const transcriptions = new Map<string, EventEnvelope>();
  let duplicateCoverage = 0;
  for (const event of events) {
    if (event.type === 'coverage.changed') {
      if (statuses.get(event.payload.claim_id) === 'COVERED' && event.payload.record.status === 'COVERED') duplicateCoverage++;
      statuses.set(event.payload.claim_id, event.payload.record.status);
    }
    if (event.type === 'speech.final') {
      const { chunk, confirmed_speaker } = event.payload;
      spoken.set(confirmed_speaker, (spoken.get(confirmed_speaker) ?? 0) + chunk.active_speech_ms);
      transcriptions.set(chunk.chunk_id, event);
    }
  }
  const mandatory = plan.claims.filter(claim => claim.mandatory);
  const covered = mandatory.filter(claim => statuses.get(claim.id) === 'COVERED').length;
  const timeline = events.filter(event => labels[event.type] && (filter === 'all' ||
    (filter === 'speech' ? event.type === 'speech.final' :
      ['coverage.changed', 'proposal.changed', 'schedule.applied', 'audio.gap'].includes(event.type))));

  function description(event: EventEnvelope) {
    switch (event.type) {
      case 'session.phase': return phases[event.payload.phase];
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
            const asset = media.find(item => item.start_ms <= time && item.end_ms >= time);
            if (asset?.available) void play(asset.id, (time - asset.start_ms) / 1000);
          }}>
            <time>{formatClock(event.t_session_ms)}</time><span><strong>{labels[event.type]}</strong>
              <span>{description(event)}</span></span>
          </button>
          {event.type === 'coverage.changed' && event.payload.record.evidence_chunk_ids.length > 0 && <div className="evidence-links">
            {event.payload.record.evidence_chunk_ids.map(key => {
              const evidence = transcriptions.get(key);
              return evidence && <a key={key} href={'#event-' + evidence.seq} onClick={() => {
                setFilter('all');
                setActiveEvent(evidence);
                requestAnimationFrame(() => document.getElementById('event-' + evidence.seq)?.scrollIntoView({ block: 'center' }));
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
          {covered === mandatory.length && <p className="muted">无漏讲的必讲论点</p>}
          {duplicateCoverage > 0 && <p className="muted">重复确认 {duplicateCoverage} 次</p>}
        </section>
        <section className="room-panel"><h2>原始录音</h2>
          {recording && <audio controls src={recording.url + '#t=' + recording.start} />}
          {media.length === 0 ? <p className="muted">{bundle.redacted ? '录音已删除' : '本次未保存录音'}</p> :
            <><div className="room-actions">{media.map(item => <button key={item.id} disabled={!item.available}
              onClick={() => play(item.id)}>回听 {formatClock(item.start_ms)}</button>)}</div>
            <button onClick={async () => {
              if (!window.confirm('确认删除本会话的原始录音？')) return;
              try {
                await api(path + '/media', access.token, { confirmed: true }, 'DELETE');
                setRecording(undefined);
                load();
              } catch (reason) { setNotice(message(reason)); }
            }}>删除录音</button></>}
        </section>
        <button onClick={() => exportReport('text')}>导出脱敏文本</button>
      </div>
    </div>
  </main>;
}
