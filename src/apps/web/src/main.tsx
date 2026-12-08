import { type FormEvent, useState } from 'react';
import { createRoot } from 'react-dom/client';
import type { RoleToken } from '../../../packages/contracts/types';
import { api, message } from './base/api';
import { Header } from './base/brand';
import HostRoom from './base/HostRoom';
import QuickRehearsal from './base/QuickRehearsal';
import { DisplayRoom, JoinRoom, MemberRoom } from './base/RoomViews';
import Replay, { History } from './base/Replay';
import Workbench from './base/Workbench';
import './base/style.css';

const hostKey = 'rehearsal.host';
function getAccess(key: string): RoleToken | null {
  try {
    const value = JSON.parse(sessionStorage.getItem(key) ?? 'null') as RoleToken | null;
    return value && Date.parse(value.expires_at) > Date.now() ? value : null;
  } catch {
    return null;
  }
}

function Entry({ onLogin }: { onLogin: (access: RoleToken) => void }) {
  const [secret, setSecret] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setLoading(true);
    setError('');
    try {
      const authorization = await api<Pick<RoleToken, 'token' | 'expires_at'>>('/auth/host', undefined, { secret });
      onLogin({ ...authorization, role: 'HOST', actor_id: 'host' });
      setSecret('');
    } catch (reason) {
      setError(message(reason));
    } finally {
      setLoading(false);
    }
  }

  return <main className="entry">
    <div className="entry-copy"><h1>Rehearsal</h1><p>从分工讲稿到团队排练。在同一个工作台准备内容、确认发言顺序和掌握现场时间。</p></div>
    <form className="entry-form" onSubmit={submit}>
      <h2>主持登录</h2>
      <label className="field">主持密钥
        <input type="password" autoComplete="current-password" value={secret} onChange={event => setSecret(event.target.value)} required />
      </label>
      <button className="primary" disabled={loading}>{loading ? '正在连接…' : '连接工作台'}</button>
      {error && <p className="alert" role="alert">{error}</p>}
    </form>
  </main>;
}

function App() {
  const [host, setHost] = useState(() => getAccess(hostKey));
  const segments = location.pathname.split('/').filter(Boolean);
  const room = segments[0] === 'sessions' ? segments[1] : undefined;
  const roomRoute = segments[2];
  const joinView = <JoinRoom onJoin={(id, access) => {
    sessionStorage.setItem('rehearsal.room.' + id, JSON.stringify(access));
    location.replace('/sessions/' + id + '/' + (access.role === 'MEMBER' ? 'member' : 'display'));
  }} />;
  if (segments[0] === 'join') return <><Header />{joinView}</>;
  if (room && (roomRoute === 'member' || roomRoute === 'display')) {
    const access = getAccess('rehearsal.room.' + room);
    if (!access) return <><Header />{joinView}</>;
    return access.role === 'MEMBER' ? <><Header /><MemberRoom id={room} access={access} /></> :
      <DisplayRoom id={room} access={access} />;
  }
  let view = <Entry onLogin={access => {
    sessionStorage.setItem(hostKey, JSON.stringify(access));
    setHost(access);
  }} />;

  if (host) {
    if (room && (roomRoute === 'host' || roomRoute === 'quick')) {
      view = <HostRoom id={room} access={host} quick={roomRoute === 'quick'} />;
    } else if (room && roomRoute === 'replay') {
      view = <Replay id={room} access={host} />;
    } else if (segments[0] === 'sessions' && !room) {
      view = <History access={host} />;
    } else if (segments[0] === 'projects') {
      view = <Workbench token={host.token} projectId={segments[1]}
        onOpenSession={id => location.assign('/sessions/' + id + '/host')} />;
    } else {
      view = <QuickRehearsal token={host.token} />;
    }
  }

  return <><Header><a href="/join">加入房间</a>{host && <a href="/projects">项目工作台</a>}
    {host && <a href="/sessions">演讲会话</a>}{host && <button type="button" onClick={() => {
    sessionStorage.removeItem(hostKey);
    setHost(null);
  }}>退出主持</button>}</Header>{view}</>;
}

createRoot(document.getElementById('root')!).render(<App />);
