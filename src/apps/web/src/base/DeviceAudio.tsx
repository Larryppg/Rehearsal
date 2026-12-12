import { useLayoutEffect, useRef, useState } from 'react';
import './deviceAudio.css';

type Take = { stream?: MediaStream; context?: AudioContext; recorder?: MediaRecorder; frame?: number };
type Clip = { name: string; url: string };

// Device-only audio is independent of the server's authenticated ASR stream.
export function DeviceAudio({ speaker, name, running, disabled = false }: {
  speaker: string | null; name: string; running: boolean; disabled?: boolean;
}) {
  const active = useRef<Take | null>(null);
  const meter = useRef<HTMLMeterElement>(null);
  const alive = useRef(true);
  const urls = useRef(new Set<string>());
  const [clips, setClips] = useState<Clip[]>([]);
  const [status, setStatus] = useState<'ask'|'off'|'opening'|'live'>('ask');
  const [keep, save] = useState(false);
  const [error, warn] = useState('');

  function stop() {
    const take = active.current;
    active.current = null;
    if (take?.frame != null) cancelAnimationFrame(take.frame);
    if (take?.recorder?.state === 'recording') take.recorder.stop();
    take?.stream?.getTracks().forEach(t => t.stop());
    void take?.context?.close().catch(() => {});
  }
  useLayoutEffect(() => {
    stop(); save(false); warn(''); setStatus('ask');
    return stop;
  }, [speaker, running, disabled]);
  useLayoutEffect(() => {
    alive.current = true;
    const leave = () => { stop(); setStatus('off'); save(false); };
    window.addEventListener('pagehide', leave);
    return () => {
      alive.current = false;
      window.removeEventListener('pagehide', leave);
      stop();
      urls.current.forEach(url => URL.revokeObjectURL(url));
      urls.current.clear();
    };
  }, []);

  async function open() {
    if (active.current || !running || disabled || !speaker) return;
    const take: Take = {};
    active.current = take;
    setStatus('opening'); warn('');
    try {
      if (!navigator.mediaDevices?.getUserMedia) throw Error('请使用支持麦克风的 HTTPS 或本机浏览器。');
      if (keep && !window.MediaRecorder) throw Error('浏览器不支持录音，请取消保留。');
      const context = new AudioContext();
      take.context = context;
      await context.resume();
      if (active.current !== take) return;
      const stream = await navigator.mediaDevices.getUserMedia({audio:true,video:false});
      if (active.current !== take) { stream.getTracks().forEach(t => t.stop()); return; }
      take.stream = stream;
      stream.getAudioTracks().forEach(t => t.onended = () => {
        if (active.current === take) { stop(); setStatus('ask'); save(false); warn('麦克风已断开。'); }
      });
      const analyser = context.createAnalyser();
      analyser.fftSize = 512;
      context.createMediaStreamSource(stream).connect(analyser);
      const samples = new Uint8Array(analyser.fftSize);
      function update() {
        if (take !== active.current) return;
        analyser.getByteTimeDomainData(samples);
        if (meter.current) meter.current.value = Math.max(...samples) - Math.min(...samples);
        take.frame = requestAnimationFrame(update);
      }
      update();
      if (keep) {
        const recorder = new MediaRecorder(stream);
        take.recorder = recorder;
        const chunks: Blob[] = [];
        const stamp = Date.now();
        recorder.ondataavailable = e => { if (e.data.size) chunks.push(e.data); };
        recorder.onstop = () => {
          if (!alive.current || !chunks.length) return;
          const type = chunks[0].type || recorder.mimeType;
          const url = URL.createObjectURL(new Blob(chunks, {type}));
          const ext = type.includes('mp4') ? 'm4a' : type.includes('ogg') ? 'ogg' : 'webm';
          urls.current.add(url);
          setClips(old => [...old, {url, name:name+'-'+stamp+'.'+ext}]);
        };
        recorder.onerror = () => {
          if (active.current === take) { stop(); setStatus('ask'); save(false); warn('录音中断，请检查片段。'); }
        };
        recorder.start();
      }
      setStatus('live');
    } catch (e) {
      if (active.current !== take) return;
      stop(); setStatus('ask'); save(false);
      warn(e instanceof DOMException ? '麦克风不可用或未获授权，仍可继续。' : String(e));
    }
  }
  const asking = running && speaker && !disabled;
  if (!asking && !clips.length) return null;
  return <aside className="device-audio">
    {asking && <><strong>{name} · 本机音频</strong>
      {status === 'ask' ? <>
        <button onClick={() => {setStatus('off'); save(false); warn('');}}>不用麦克风</button>
        <label><input type="checkbox" checked={keep} onChange={e => save(e.target.checked)}/> 保留本机录音</label>
        <button onClick={open}>同意并使用本机麦克风</button>
        <small>请先征得在场者同意。仅本机测音量，勾选后生成可下载录音，不上传。换人即停。</small>
      </> : status === 'off' ? <button onClick={() => setStatus('ask')}>未采音 · 更改</button> :
        <><span>{status === 'opening' ? '等待权限' : keep ? '本机录音中' : '仅测音量'}</span>
          <meter aria-label="本机音量" ref={meter} min={0} max={255}/>
          <button onClick={() => {stop(); save(false); setStatus('off');}}>停止本机采音</button></>}
      {error && <span role="alert">{error}</span>}</>}
    {clips.length > 0 && <details><summary>本机片段 × {clips.length} · 离开前请下载</summary>
      {clips.map(c => <div key={c.url}><a href={c.url} download={c.name}>下载 {c.name}</a>
        <button onClick={() => {
          URL.revokeObjectURL(c.url); urls.current.delete(c.url); setClips(old => old.filter(item => item !== c));
        }}>移除</button></div>)}</details>}
  </aside>;
}
