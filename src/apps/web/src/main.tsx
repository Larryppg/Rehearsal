import { type FormEvent, useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';
import type { RoleToken } from '../../../packages/contracts/types';
import { ApiError, api, message } from './base/api';
import { Header } from './base/brand';
import HostRoom from './base/HostRoom';
import QuickRehearsal from './base/QuickRehearsal';
import { DisplayRoom, JoinRoom, MemberSeats } from './base/RoomViews';
import Replay, { History } from './base/Replay';
import Workbench from './base/Workbench';
import Setup from './base/Setup';
import { StageStart } from './base/Stage';
import './base/style.css';
import { Roadshow } from './demo/Roadshow';
import { Pitch, Welcome } from './demo/Pitch';

const hostKey = 'rehearsal.host';
type HostLogin = Pick<RoleToken, 'token' | 'expires_at'>;

function asHost(access: HostLogin): RoleToken {
  return { ...access, role: 'HOST', actor_id: 'host' };
}

function getAccess(key: string): RoleToken | null {
  try {
    const value = JSON.parse(sessionStorage.getItem(key) ?? 'null') as RoleToken | null;
    return value && Date.parse(value.expires_at) > Date.now() ? value : null;
  } catch {
    return null;
  }
}

function Entry({ launchFailed, onLogin }: { launchFailed: boolean; onLogin: (access: RoleToken) => void }) {
  const [secret, setSecret] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setLoading(true);
    setError('');
    try {
      const authorization = await api<HostLogin>('/auth/host', undefined, { secret });
      onLogin(asHost(authorization));
      setSecret('');
    } catch (reason) {
      setError(message(reason));
    } finally {
      setLoading(false);
    }
  }

  return <main className="entry">
    <Welcome login/>
    <form className="entry-form" onSubmit={submit}>
      <h2>主持登录</h2>
      <a href="/director.html">免登录 · 多角色体验台</a>
      {launchFailed && <p role="status">启动链接已失效，请重新打开工作台。</p>}
      <p>在主持电脑上双击 START.bat 可直接进入快速试讲，也可以用主持密钥登录。</p>
      <label className="field">主持密钥
        <input id="host-secret" type="password" autoComplete="current-password" value={secret} onChange={event => setSecret(event.target.value)} required />
      </label>
      <button className="primary" disabled={loading}>{loading ? '正在连接…' : '连接工作台'}</button>
      {error && <p className="alert" role="alert">{error}</p>}
    </form>
  </main>;
}

function App({ launchFailed = false }: { launchFailed?: boolean }) {
  const [host, setHost] = useState(() => getAccess(hostKey));
  const [loggingOut, setLoggingOut] = useState(false);
  const [logoutError, setLogoutError] = useState('');

  useEffect(() => {
    function restore(event: PageTransitionEvent) {
      if (event.persisted) setHost(getAccess(hostKey));
    }
    window.addEventListener('pageshow', restore);
    return () => window.removeEventListener('pageshow', restore);
  }, []);

  async function logout() {
    if (!host || loggingOut) return;
    setLoggingOut(true);
    setLogoutError('');
    try {
      await api('/auth/host/logout', host.token, undefined, 'POST');
    } catch (error) {
      if (!(error instanceof ApiError && error.code === 'UNAUTHENTICATED')) {
        setLogoutError('退出失败，请重试。' + message(error));
        return;
      }
    } finally {
      setLoggingOut(false);
    }
    sessionStorage.removeItem(hostKey);
    setHost(null);
  }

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
    return access.role === 'MEMBER' ? <MemberSeats id={room} access={access} /> :
      <DisplayRoom id={room} access={access} />;
  }
  let view = <Entry launchFailed={launchFailed} onLogin={access => {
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
    } else if (segments[0] === 'stage') {
      view = <StageStart token={host.token} />;
    } else if (segments[0] === 'setup') {
      view = <Setup token={host.token} />;
    } else if (segments[0] === 'projects') {
      view = <Workbench token={host.token} projectId={segments[1]}
        onOpenSession={id => location.assign('/sessions/' + id + '/host')} />;
    } else {
      view = <QuickRehearsal token={host.token} />;
    }
  }

  return <><Header><a href="/join">加入房间</a>{host && <a href="/projects">项目工作台</a>}
    {host && <a href="/sessions">演讲会话</a>}{host && <button type="button" onClick={logout} disabled={loggingOut}>
      {loggingOut ? '正在退出…' : '退出主持'}
    </button>}</Header>{logoutError && <p className="alert" role="alert">{logoutError}</p>}{view}</>;
}

function startApp() {
  const root = createRoot(document.getElementById('root')!);
  if (location.pathname === '/demo' || location.pathname === '/demo/') {
    const exit = () => location.assign('/');
    root.render(location.search === '?explore' ? <Roadshow onExit={exit} /> : <Pitch exit={exit} />);
    return;
  }
  let latestAttempt = 0;

  async function connect(ticket: string | null, attempt: number) {
    try {
      const access = await api<HostLogin>('/auth/host/startup', undefined, { ticket });
      if (attempt !== latestAttempt) return;
      sessionStorage.setItem(hostKey, JSON.stringify(asHost(access)));
    } catch {
      if (attempt === latestAttempt) root.render(<App launchFailed />);
      return;
    }
    root.render(<App />);
  }

  function useLaunchLink() {
    if (location.pathname !== '/' || !location.hash.startsWith('#launch=')) return false;
    const ticket = new URLSearchParams(location.hash.slice(1)).get('launch');
    history.replaceState(history.state, '', location.pathname + location.search);
    root.render(<><Header /><main className="entry"><p role="status">正在连接快速试讲…</p></main></>);
    void connect(ticket, ++latestAttempt);
    return true;
  }

  window.addEventListener('hashchange', useLaunchLink);
  if (!useLaunchLink()) root.render(<App />);
}

startApp();
