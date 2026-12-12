import { useCallback, useEffect, useRef, useState } from 'react';
import type {
  EventEnvelope, MemberView, PublicView, RoleToken, SessionSnapshot,
} from '../../../../packages/contracts/types';
import { api, message } from './api';

type View = SessionSnapshot | MemberView | PublicView;
type Status = 'CONNECTING' | 'ONLINE' | 'STALE' | 'OFFLINE' | 'RECONNECTING';
type Packet =
  | { kind: 'snapshot' | 'view.updated'; view: View }
  | { kind: 'event.redacted'; seq: number }
  | { kind: 'event'; event: EventEnvelope }
  | { kind: 'pong'; seq: number; elapsed_ms: number }
  | { kind: 'error'; message: string }
  | { kind: 'speech.partial' | 'schedule.notice'; text: string };

export const phaseLabel = { DRAFT: '草稿', READY: '已就绪', RUNNING: '进行中', PAUSED: '已暂停',
  ENDED: '已结束', ABORTED: '已中止' };

function apply(state: SessionSnapshot, event: EventEnvelope): SessionSnapshot {
  const next = { ...state, ...event.clock, seq: event.seq, state_rev: event.state_rev };
  switch (event.type) {
    case 'session.created': return event.payload.snapshot;
    case 'session.phase':
      if (state.phase === 'READY' && event.payload.phase === 'RUNNING') {
        next.identity_state = 'ACTIVE';
        next.identity_candidate = null;
      }
      return { ...next, ...event.payload };
    case 'speaker.changed':
      return { ...next, active_speaker: event.payload.speaker_id, identity_state: event.payload.identity_state,
        identity_candidate: null };
    case 'identity.changed':
      return { ...next, identity_state: event.payload.identity_state, identity_candidate: event.payload.candidate_id };
    case 'cursor.changed':
      return { ...next, cursor: event.payload.segment_id, started_segments: event.payload.started_segments,
        track_state: event.payload.track_state };
    case 'tracking.changed': return { ...next, track_state: event.payload.track_state };
    case 'coverage.changed': return { ...next, coverage: { ...state.coverage, [event.payload.claim_id]: event.payload.record } };
    case 'slide.changed':
    case 'proposal.changed':
    case 'schedule.applied':
    case 'eta.updated': return { ...next, ...event.payload };
    case 'asr.changed': return { ...next, asr_state: event.payload.asr_state };
    case 'audio.consent_changed': return { ...next, audio_consent: event.payload.allowed, record_audio: event.payload.record_audio };
    case 'session.recovered':
      return { ...next, phase: 'PAUSED', identity_state: 'UNKNOWN', identity_candidate: null,
        track_state: 'MANUAL', asr_state: 'STOPPED', estimates: [] };
    default: return next;
  }
}

export function useRoom<T extends View>(id: string, access: RoleToken) {
  const [state, setState] = useState<T>();
  const [status, setStatus] = useState<Status>('CONNECTING');
  const [error, setError] = useState('');
  const [preview, setPreview] = useState('');
  const [lastFinal, setLastFinal] = useState('');
  const [scheduleNotice, setScheduleNotice] = useState('');
  const [elapsed, setElapsed] = useState(0);
  const current = useRef<T | undefined>(undefined);
  const sample = useRef({ elapsed: 0, at: performance.now() });
  const lastSeq = useRef(0);

  const adopt = useCallback((view: T) => {
    if (view.seq < lastSeq.current) return;
    current.current = view;
    lastSeq.current = view.seq;
    sample.current = { elapsed: view.elapsed_ms ?? 0, at: performance.now() };
    setElapsed(sample.current.elapsed);
    setState(view);
  }, []);
  const refresh = useCallback(async () => {
    try {
      adopt(await api<T>('/sessions/' + id + '/snapshot', access.token));
    } catch (reason) {
      setError(message(reason));
    }
  }, [access.token, adopt, id]);

  useEffect(() => {
    let stopped = false;
    let socket: WebSocket | undefined;
    let retry: number | undefined;
    let delay = 1000;
    let last = performance.now();

    function start() {
      const protocol = location.protocol === 'https:' ? 'wss:' : 'ws:';
      const ws = new WebSocket(protocol + '//' + location.host + '/api/v1/sessions/' + id + '/ws');
      socket = ws;
      last = performance.now();
      ws.onopen = () => ws.send(JSON.stringify({ kind: 'auth', token: access.token, last_seq: lastSeq.current }));
      ws.onmessage = event => {
        if (stopped) return;
        const data = JSON.parse(event.data) as Packet;
        last = performance.now();
        if (data.kind === 'error') {
          setError(data.message);
          return;
        }
        if (data.kind === 'snapshot') {
          setPreview('');
          setScheduleNotice('');
          adopt(data.view as T);
          delay = 1000;
          setError('');
        }
        if (data.kind === 'speech.partial') setPreview(data.text);
        if (data.kind === 'schedule.notice') setScheduleNotice(data.text);
        const seq = data.kind === 'view.updated' ? data.view.seq :
          data.kind === 'event' ? data.event.seq : data.kind === 'event.redacted' ? data.seq : null;
        if (seq !== null && seq > lastSeq.current) {
          if (seq !== lastSeq.current + 1) ws.send(JSON.stringify({ kind: 'snapshot.request' }));
          else if (data.kind === 'view.updated') adopt(data.view as T);
          else if (data.kind === 'event' && current.current && 'plan_rev' in current.current) {
            if (data.event.type === 'speech.final') {
              setLastFinal(data.event.payload.chunk.text);
              setPreview('');
            }
            if (data.event.type === 'session.phase' || data.event.type === 'asr.changed') setPreview('');
            if (data.event.type === 'proposal.changed' || data.event.type === 'schedule.applied' ||
                data.event.type === 'session.phase' || data.event.type === 'cursor.changed' ||
                data.event.type === 'speaker.changed') setScheduleNotice('');
            adopt(apply(current.current, data.event) as T);
          } else lastSeq.current = seq;
        }
        if (data.kind === 'pong') {
          if (data.seq > lastSeq.current) ws.send(JSON.stringify({ kind: 'snapshot.request' }));
          else if (data.seq === lastSeq.current) sample.current = { elapsed: data.elapsed_ms, at: last };
        }
        setStatus('ONLINE');
      };
      ws.onclose = event => {
        if (stopped) return;
        setPreview('');
        setScheduleNotice('');
        setStatus('OFFLINE');
        if (event.code === 4401 || event.code === 4403) return;
        retry = window.setTimeout(() => {
          setStatus('RECONNECTING');
          start();
        }, delay);
        delay = Math.min(8000, delay * 2);
      };
    }

    start();
    const heartbeat = window.setInterval(() => {
      const time = performance.now() - last;
      if (time >= 10000 && socket?.readyState !== WebSocket.CLOSED) {
        socket?.close();
        setStatus('OFFLINE');
      } else if (socket?.readyState === WebSocket.OPEN) {
        if (time >= 6000) setStatus('STALE');
        socket.send(JSON.stringify({ kind: 'ping' }));
      }
    }, 2000);
    const timer = window.setInterval(() => {
      if (current.current?.phase === 'RUNNING' && current.current.elapsed_ms !== null) {
        setElapsed(sample.current.elapsed + Math.max(0, performance.now() - sample.current.at));
      }
    }, 250);
    return () => {
      stopped = true;
      window.clearInterval(heartbeat);
      window.clearInterval(timer);
      window.clearTimeout(retry);
      socket?.close();
    };
  }, [access.token, adopt, id]);

  return { state, status, error, elapsed, preview, lastFinal, scheduleNotice, refresh };
}
