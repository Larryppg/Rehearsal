import { type Ref, useEffect, useImperativeHandle, useRef, useState } from 'react';
import type { Command, RoleToken, SessionSnapshot } from '../../../../packages/contracts/types';
import { message } from './api';
import { decodeTestAudio, TEST_AUDIO_FORMATS, TEST_AUDIO_SOURCE } from './audioFile';

type Capture = { context: AudioContext; stream?: MediaStream; websocket?: WebSocket };
export type AudioControls = { flush: () => Promise<void> };

export default function AudioPanel({ state, access, connected, disabled, dispatch, ref, quick = false }: {
  state: SessionSnapshot; access: RoleToken; connected: boolean; disabled: boolean;
  dispatch: (action: Command['action'], payload?: Command['payload']) => Promise<void>;
  ref?: Ref<AudioControls>;
  quick?: boolean;
}) {
  const capture = useRef<Capture | null>(null);
  const pendingStop = useRef<Promise<void> | null>(null);
  const generation = useRef(0);
  const [activity, setActivity] = useState<'idle' | 'opening' | 'streaming' | 'stopping'>('idle');
  const [note, setNote] = useState('');
  const [record, setRecord] = useState(false);
  const [testFile, setTestFile] = useState<File | null>(null);
  const [usingFile, setUsingFile] = useState(false);
  const permitted = state.phase === 'RUNNING' && state.audio_consent && connected;
  const listening = permitted && activity === 'streaming';

  async function finish(flush: boolean) {
    generation.current++;
    const current = capture.current;
    capture.current = null;
    if (!current && flush && pendingStop.current) await pendingStop.current;
    if (current) {
      current.stream?.getTracks().forEach(track => track.stop());
      void current.context.close().catch(() => {});
      if (flush && current.websocket?.readyState === WebSocket.OPEN) {
        setActivity('stopping');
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
    setRecord(false);
    void finish(false);
  }, [state.active_speaker]);

  useEffect(() => {
    if (!permitted) void finish(false);
  }, [permitted]);
  useEffect(() => () => {
    generation.current++;
    capture.current?.stream?.getTracks().forEach(track => track.stop());
    capture.current?.websocket?.close();
    void capture.current?.context.close().catch(() => {});
  }, []);

  async function begin(file?: File) {
    if (capture.current || pendingStop.current) return;
    const run = ++generation.current;
    setNote('');
    setUsingFile(Boolean(file));
    setActivity('opening');
    try {
      if (!window.isSecureContext) throw new Error('音频输入需要 localhost 或 HTTPS。');
      const context = new AudioContext({ sampleRate: 16000 });
      const current: Capture = { context };
      capture.current = current;
      if (context.sampleRate !== 16000) throw new Error('浏览器未能建立 16 kHz 音频通道。');
      const buffer = file ? await decodeTestAudio(file, context) : null;
      if (!file) {
        if (!navigator.mediaDevices?.getUserMedia) throw new Error('浏览器无法访问麦克风。');
        const stream = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1 }, video: false });
        if (run !== generation.current) {
          stream.getTracks().forEach(track => track.stop());
          return;
        }
        current.stream = stream;
        for (const track of stream.getAudioTracks()) {
          track.addEventListener('ended', () => {
            if (run !== generation.current) return;
            setNote('麦克风已断开，计时继续。');
            void finish(false);
          }, { once: true });
        }
      }
      if (run !== generation.current) return;
      await context.audioWorklet.addModule('/pcm-worklet.js');
      if (run !== generation.current) return;
      const node = new AudioWorkletNode(context, 'rehearsal-pcm');
      const connection = new WebSocket((location.protocol === 'https:' ? 'wss://' : 'ws://') +
        location.host + '/api/v1/sessions/' + state.session_id + '/audio');
      current.websocket = connection;
      connection.onopen = () => connection.send(JSON.stringify({ kind: 'auth', token: access.token, last_seq: null }));
      connection.onmessage = event => {
        const payload = JSON.parse(event.data);
        if (payload.kind === 'audio.ready') {
          connection.send(JSON.stringify({ source_id: file ? TEST_AUDIO_SOURCE : 'host-mic', epoch: payload.epoch,
            sample_rate: 16000, channels: 1, format: 'pcm_s16le' }));
        } else if (payload.kind === 'audio.started' && run === generation.current) {
          const silence = context.createGain();
          silence.gain.value = 0;
          node.connect(silence).connect(context.destination);
          void context.resume().then(() => {
            if (run !== generation.current) return;
            if (buffer) {
              const source = context.createBufferSource();
              source.buffer = buffer;
              source.connect(node);
              source.onended = () => {
                if (run === generation.current) node.port.postMessage('flush');
              };
              source.start();
            } else if (current.stream) {
              context.createMediaStreamSource(current.stream).connect(node);
            }
            setActivity('streaming');
          }).catch(error => {
            if (run !== generation.current) return;
            setNote(message(error));
            void finish(false);
          });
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
        if (event.data === 'flushed') {
          void finish(true).then(() => setNote('文件识别已结束，可结束试讲并查看复盘。'));
          return;
        }
        if (connection.bufferedAmount > 20 * 3208) {
          setNote('网络拥堵，采音已停止。');
          finish(false);
        } else connection.send(event.data);
      };
    } catch (error) {
      if (run !== generation.current) return;
      const reason = error instanceof DOMException ? error.name : '';
      setNote(reason === 'NotFoundError' ? '未检测到可用麦克风，计时继续。' :
        reason === 'NotAllowedError' ? '未取得麦克风权限，计时继续。' : message(error));
      finish(false);
    }
  }

  const status = quick ? (listening ? (usingFile ? '正在识别测试音频' : '已在听') : '当前仅计时') :
    listening ? '本地识别中' : activity === 'opening' ? '正在准备采音' :
    state.asr_state === 'DEGRADED' ? '音频异常 · 手动可用' : '麦克风未开启';
  return <section className="room-panel">
    <div className="panel-heading"><h2>{quick ? '音频输入' : '语音与跟稿'}</h2>
      <span aria-live="polite">{status}</span></div>
    {quick && <label className="field">测试音频文件
      <input type="file" accept={TEST_AUDIO_FORMATS} disabled={disabled || activity !== 'idle'} onChange={event => {
        setTestFile(event.target.files?.[0] ?? null);
        setNote('');
      }} />
      <small className="muted">WAV 或 MP3，最多 50 MB、10 分钟。请使用获准处理的录音。</small>
    </label>}
    {quick && activity === 'opening' && <p className="muted">{usingFile ? '正在准备测试音频…' : '正在准备麦克风…'}</p>}
    {!state.audio_consent ? <>
      <p className="muted">{quick ? '同意后可使用音频输入。语音在本机识别，保留文字记录。' :
        '开始采音前须取得所有当前参与者同意。音频由本机处理，默认仅保留文字记录。'}</p>
      {!quick && <label><input type="checkbox" checked={record} onChange={event => setRecord(event.target.checked)} /> 同意保存本地录音</label>}
      <div className="room-actions"><button disabled={disabled} onClick={() => dispatch('audio.consent',
        { allowed: true, record_audio: !quick && record })}>
        {quick ? (testFile ? '我同意处理所选音频' : '我同意使用麦克风') : '参与者已同意采音'}</button></div>
    </> : <div className="room-actions">
      {activity === 'idle' ? <>
        {quick && testFile && <button className="primary" disabled={!permitted || disabled}
          onClick={() => begin(testFile)}>开始识别文件</button>}
        <button className={testFile ? undefined : 'primary'} disabled={!permitted || disabled}
          onClick={() => begin()}>开启麦克风</button>
      </> :
        <button disabled={activity === 'stopping'} onClick={() => finish(true)}>
          {activity === 'stopping' ? '正在结束音频输入…' : usingFile ? '停止识别文件' : '停止麦克风'}
        </button>}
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
