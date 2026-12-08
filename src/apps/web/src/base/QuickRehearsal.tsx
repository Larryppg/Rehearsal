import { type FormEvent, useRef, useState } from 'react';
import type { SessionSnapshot } from '../../../../packages/contracts/types';
import { api, message, uid } from './api';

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

  return <main className="quick-entry">
    <form className="entry-form" onSubmit={start} aria-busy={starting}>
      <h1>快速试讲</h1>
      <label className="field">讲稿
        <textarea aria-label="讲稿" autoFocus rows={10} maxLength={20000} required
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
