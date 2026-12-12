import { type FormEvent, useRef, useState } from 'react';
import type { SessionSnapshot } from '../../../../packages/contracts/types';
import { api, message, uid } from './api';
import { Welcome } from '../demo/Pitch';

export default function QuickRehearsal({ token }: { token: string }) {
  const [script, setScript] = useState('');
  const [starting, setStarting] = useState(false);
  const [error, setError] = useState('');
  const requestId = useRef<string | null>(null);

  async function start(event: FormEvent) {
    event.preventDefault();
    if (starting || !script.trim()) return;
    requestId.current ??= uid();
    setStarting(true);
    setError('');
    try {
      const session = await api<SessionSnapshot>('/sessions/quick', token, {
        script, request_id: requestId.current,
      });
      location.assign('/sessions/' + session.session_id + '/quick');
    } catch (reason) {
      setError(message(reason));
      setStarting(false);
    }
  }

  return <main className="quick-entry welcome-home">
    <Welcome disabled={starting} team={<><a className="button primary" href="/setup" onClick={e => {
      if (starting || (script.trim() && !window.confirm('离开后当前试讲稿将丢失，继续开始团队排练？'))) e.preventDefault();
    }}>开始团队排练</a>
      <a className="button" href="/stage" onClick={e => {
        if (starting || (script.trim() && !confirm('离开后当前试讲稿将丢失，继续现场路演？'))) e.preventDefault();
      }}>现场路演</a></>}/>
    <form className="entry-form" onSubmit={start} aria-busy={starting}>
      <h1>快速试讲</h1>
      <div className="quick-entry-actions">
        <button type="button" disabled={starting || !!script.trim()} onClick={() => {
          requestId.current = null;
          setError('');
          setScript('四个人，十分钟的路演。第一位同学多讲了四十秒，最后一位还来得及讲完结论吗？\n我们可以省去小林找座位的故事，但必须讲清这条规则。\n预约开始后 10 分钟内未签到，系统会自动释放座位。');
        }}>填入示例</button>
        {!starting && <a href="/projects" onClick={event => {
          if (script.trim() && !window.confirm('离开后当前试讲稿将丢失，继续打开团队工作台？')) event.preventDefault();
        }}>打开团队工作台</a>}
      </div>
      <label className="field">讲稿
        <textarea aria-label="讲稿" rows={10} maxLength={20000} required
          placeholder="在这里粘贴一段讲稿" value={script} readOnly={starting}
          onChange={event => {
            setScript(event.target.value);
            requestId.current = null;
            setError('');
          }} />
      </label>
      <div className="quick-entry-actions">
        <button className="primary" disabled={starting || !script.trim()}>
          {starting ? '正在开始…' : '开始试讲'}
        </button>
        <span className="muted">单人 · 5 分钟</span>
      </div>
      {error && <p className="alert" role="alert">{error}</p>}
    </form>
  </main>;
}
