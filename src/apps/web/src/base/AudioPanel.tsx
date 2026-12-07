import { type Ref, useEffect, useImperativeHandle, useRef, useState } from 'react';
import type { Command, RoleToken, SessionSnapshot } from '../../../../packages/contracts/types';
import { message } from './api';

type Capture = { context: AudioContext; stream: MediaStream; websocket?: WebSocket };
export type AudioControls = { flush: () => Promise<void> };

export default function AudioPanel({ state, access, connected, disabled, dispatch, ref }: {
  state: SessionSnapshot; access: RoleToken; connected: boolean; disabled: boolean;
  dispatch: (action: Command['action'], payload?: Command['payload']) => Promise<void>;
  ref?: Ref<AudioControls>;
}) {
  const capture = useRef<Capture | null>(null);
  const pendingStop = useRef<Promise<void> | null>(null);
  const generation = useRef(0);
  const [activity, setActivity] = useState<'idle' | 'opening' | 'streaming'>('idle');
  const [note, setNote] = useState('');
  const [record, setRecord] = useState(false);
  const permitted = state.phase === 'RUNNING' && state.audio_consent && connected;

  async function finish(flush: boolean) {
    generation.current++;
    const current = capture.current;
    capture.current = null;
    if (!current && flush && pendingStop.current) await pendingStop.current;
    if (current) {
      current.stream.getTracks().forEach(track => track.stop());
      void current.context.close().catch(() => {});
      if (flush && current.websocket?.readyState === WebSocket.OPEN) {
        const connection = current.websocket;
        const stopping = new Promise<void>(resolve => {
          const settle = () => {
            window.clearTimeout(timeout);
            connection.removeEventListener('close', settle);
            connection.removeEventListener('message', receive);
            connection.close();
            resolve();
          };
          const receive = (event: MessageEvent) => {
            if (JSON.parse(event.data).kind === 'audio.stopped') settle();
          };
          const timeout = window.setTimeout(settle, 3500);
          connection.addEventListener('close', settle);
          connection.addEventListener('message', receive);
          connection.send(JSON.stringify({ kind: 'audio.stop' }));
        });
        pendingStop.current = stopping;
        await stopping;
        if (pendingStop.current === stopping) pendingStop.current = null;
      } else current.websocket?.close();
    }
    setActivity('idle');
  }
  useImperativeHandle(ref, () => ({ flush: () => finish(true) }));

  useEffect(() => {
    if (!permitted) void finish(false);
  }, [permitted]);
  useEffect(() => () => {
    generation.current++;
    capture.current?.stream.getTracks().forEach(track => track.stop());
    capture.current?.websocket?.close();
    void capture.current?.context.close().catch(() => {});
  }, []);

  async function begin() {
    const run = ++generation.current;
    setNote('');
    setActivity('opening');
    let context: AudioContext | undefined;
    try {
      if (!navigator.mediaDevices?.getUserMedia) throw new Error('麦克风需要 localhost 或 HTTPS。');
      context = new AudioContext({ sampleRate: 16000 });
      if (context.sampleRate !== 16000) throw new Error('浏览器未能建立 16 kHz 音频通道。');
      const stream = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1 }, video: false });
      if (run !== generation.current) {
        stream.getTracks().forEach(track => track.stop());
        await context.close();
        return;
      }
      capture.current = { context, stream };
      await context.audioWorklet.addModule('/pcm-worklet.js');
      if (run !== generation.current) return;
      const node = new AudioWorkletNode(context, 'rehearsal-pcm');
      const connection = new WebSocket((location.protocol === 'https:' ? 'wss://' : 'ws://') +
        location.host + '/api/v1/sessions/' + state.session_id + '/audio');
      capture.current.websocket = connection;
      connection.onopen = () => connection.send(JSON.stringify({ kind: 'auth', token: access.token, last_seq: null }));
      connection.onmessage = event => {
        const payload = JSON.parse(event.data);
        if (payload.kind === 'audio.ready') {
          connection.send(JSON.stringify({ source_id: 'host-mic', epoch: payload.epoch,
            sample_rate: 16000, channels: 1, format: 'pcm_s16le' }));
        } else if (payload.kind === 'audio.started' && run === generation.current && context) {
          context.createMediaStreamSource(stream).connect(node);
          const silence = context.createGain();
          silence.gain.value = 0;
          node.connect(silence).connect(context.destination);
          void context.resume().catch(error => { setNote(message(error)); finish(false); });
          setActivity('streaming');
        } else if (payload.kind === 'error' && run === generation.current) {
          setNote(payload.message);
          finish(false);
        }
      };
      connection.onclose = () => {
        if (run === generation.current) {
          setNote('音频断开，可重新连接，或手动跟稿。');
          finish(false);
        }
      };
      node.port.onmessage = event => {
        if (run !== generation.current || connection.readyState !== WebSocket.OPEN) return;
        if (connection.bufferedAmount > 20 * 3208) {
          setNote('网络拥堵，采音已停止。');
          finish(false);
        } else connection.send(event.data);
      };
    } catch (error) {
      if (run !== generation.current) return;
      if (!capture.current && context) void context.close().catch(() => {});
      setNote(message(error));
      finish(false);
    }
  }

  return <section className="room-panel">
    <div className="panel-heading"><h2>语音与跟稿</h2><span>{activity === 'streaming' ? '本地识别中' :
      activity === 'opening' ? '正在准备采音' : state.asr_state === 'DEGRADED' ? '音频异常 · 手动可用' : '麦克风未开启'}</span></div>
    {!state.audio_consent ? <>
      <p className="muted">开始采音前须取得所有当前参与者同意。音频由本机处理，默认仅保留文字记录。</p>
      <label><input type="checkbox" checked={record} onChange={event => setRecord(event.target.checked)} /> 同意保存本地录音</label>
      <div className="room-actions"><button disabled={disabled} onClick={() => dispatch('audio.consent',
        { allowed: true, record_audio: record })}>参与者已同意采音</button></div>
    </> : <div className="room-actions">
      {activity === 'idle' ? <button className="primary" disabled={!permitted || disabled} onClick={begin}>开启麦克风</button> :
        <button onClick={() => finish(true)}>停止麦克风</button>}
      <button disabled={disabled} onClick={() => {
        finish(false);
        void dispatch('audio.consent', { allowed: false, record_audio: false });
      }}>撤销采音同意</button>
      <button disabled={disabled || (state.track_state === 'MANUAL' && activity !== 'streaming')}
        onClick={() => dispatch('tracking.set', { mode: state.track_state === 'MANUAL' ? 'TRACKING' : 'MANUAL' })}>
        {state.track_state === 'MANUAL' ? '启用自动跟稿' : '手动接管'}
      </button>
    </div>}
    {note && <p className="alert" role="alert">{note}</p>}
  </section>;
}
