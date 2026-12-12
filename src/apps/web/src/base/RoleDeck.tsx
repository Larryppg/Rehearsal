import { useState, type ReactNode } from 'react';
import type { MemberView, PlanRevision, RoleToken, SessionSnapshot } from '../../../../packages/contracts/types';
import { api, message } from './api';
import { DeviceAudio } from './DeviceAudio';
import { DisplayRoom, MemberRoom } from './RoomViews';

type Seat = { name: string; access: RoleToken };
export function RoleDeck({ state, plan, access, children, online, onSwitch, changeSpeaker, disabled }: {
  state:SessionSnapshot; plan:PlanRevision; access:RoleToken; children:ReactNode; online:boolean; disabled:boolean;
  onSwitch:()=>Promise<void>; changeSpeaker:(id:string)=>void;
}) {
  const [seats, setSeats] = useState<Record<string,Seat>>({});
  const [view, viewAs] = useState('host');
  const [busy, wait] = useState(false);
  const [error, warn] = useState('');
  const [code, enter] = useState('');
  const id = state.session_id;
  const path = '/sessions/'+id;
  const demo = state.source === 'SIMULATION' && state.mode === 'REHEARSAL';
  const current = plan.members.find(m => m.id === state.active_speaker);
  const seat = seats[view];
  const running = state.phase === 'RUNNING';
  const options = demo ? [...plan.members.map(m => ({ key:'m:'+m.id, name:m.display_name })),
    {key:'display', name:'投影'}] : Object.entries(seats).map(([key,item]) => ({key,name:item.name}));

  async function select(key: string, name: string) {
    if (busy || key === view) return;
    wait(true); warn('');
    try {
      if (view === 'host') await onSwitch();
      if (key !== 'host' && (!seats[key] || Date.parse(seats[key].access.expires_at) <= Date.now())) {
        let invite = code.trim();
        if (demo) {
          const member = key.startsWith('m:');
          invite = (await api<{code:string}>(path+'/invites',access.token,
            { role:member?'MEMBER':'DISPLAY', member_id:member?key.slice(2):null })).code;
        } else if (!invite) throw Error('请使用分配给你的本房间邀请码。');
        const token = await api<RoleToken>(path+'/join', undefined, {code:invite});
        if (token.role === 'MEMBER') {
          const own = await api<MemberView>(path+'/snapshot',token.token);
          key = 'm:'+own.member_id;
          name = plan.members.find(m => m.id === own.member_id)?.display_name || '成员';
        } else { key = 'display'; name = '投影'; }
        setSeats(old => ({...old,[key]:{name,access:token}}));
        enter('');
      }
      viewAs(key);
    } catch (e) { warn(message(e)); } finally { wait(false); }
  }
  const deciding = !demo && !seat && ['PENDING','PARTIALLY_ACKED'].includes(state.proposal?.status || '');
  return <div className="role-deck" data-deciding={deciding}>
    <nav aria-label="操作视角" className="role-rail">
      <strong>{demo ? '演示总控' : '本机角色'}</strong>
      {[{key:'host',name:'主持'},...options].map(item => <button key={item.key}
        aria-pressed={view === item.key} disabled={busy} onClick={() => select(item.key,item.name)}>{item.name}</button>)}
      {!demo && <details><summary>添加已授权角色</summary>
        <form onSubmit={e => {e.preventDefault(); void select('join','');}}>
          <input type="password" required placeholder="本房间一次性邀请码" aria-label="添加角色邀请码"
            value={code} onChange={e => enter(e.target.value)}/>
          <button disabled={busy}>加入并切换</button>
        </form></details>}
      {demo && running && <label>台上发言人　<select aria-label="台上发言人" disabled={disabled || busy}
        value={state.active_speaker ?? ''} onChange={e => changeSpeaker(e.target.value)}>
        {plan.members.map(m => <option key={m.id} value={m.id}>{m.display_name}</option>)}</select></label>}
      {busy && <span>正在切换…</span>}
      {error && <span role="alert">{error}</span>}
    </nav>
    {demo && <div className="role-note">独立演示房 · 切换操作视角不换发言人。这里可以操作所有席位，公开投影请使用单独的投影链接。</div>}
    <DeviceAudio speaker={state.active_speaker} name={current?.display_name || '发言人'} running={running}
      disabled={!online || state.audio_consent}/>
    {!seat ? children : seat.access.role === 'MEMBER' ?
      <MemberRoom key={view} access={seat.access} id={id}/> : <DisplayRoom key={view} access={seat.access} id={id}/>}
  </div>;
}
