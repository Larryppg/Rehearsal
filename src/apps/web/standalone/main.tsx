import { useState } from 'react';
import { createRoot } from 'react-dom/client';
import type { FixtureBundle, MemberView, PublicView, ReplayBundle } from '../../../packages/contracts/types';
import memberData from '../../../tests/fixtures/c/member_view.json';
import firstData from '../../../tests/fixtures/c/replay_round1.json';
import secondData from '../../../tests/fixtures/c/replay_round2.json';
import unmappedData from '../../../tests/fixtures/c/replay_unmapped.json';
import publicData from '../../../tests/fixtures/public_view.json';
import simulation from '../../../tests/fixtures/session_simulation.json';
import Console from '../src/enhanced/Console';
import ReplayStudio from '../src/enhanced/ReplayStudio';
import { ComparisonStudio } from '../src/enhanced/ComparisonStudio';
import '../src/base/style.css';
import './preview.css';

const first = firstData as ReplayBundle;
const second = secondData as ReplayBundle;
const member = memberData as MemberView;
const host = simulation as FixtureBundle;
const sections = ['控制台', '多轨复盘', '排练对比', '设计规范', '开关测试'];

function Display({ view }: { view: PublicView }) {
  return <section className="display-slide"><h2>{view.public_slide}</h2><p>{view.public_caption}</p></section>;
}

function ConsolePreview() {
  const [role, setRole] = useState('成员');
  const [mode, setMode] = useState('在线');
  const [action, setAction] = useState('');
  const common = { online: mode !== '离线', busy: false, dispatch: setAction as (value: string) => void };
  const proposal = mode === '在线' ? null : {
    id: 'demo', status: 'PENDING' as const, own_budget_ms: 120000, own_selected_variants: member.own_selected_variants,
    basis_state_rev: member.state_rev, expires_ms: mode === '过期提案' ? 4000 : 19000, own_ack: false,
  };
  return <>
    <div className="demo-toolbar">
      {['成员', '主持', '投影'].map(label => <button key={label} aria-pressed={role === label}
        onClick={() => { setRole(label); setAction(''); }}>{label}</button>)}
      {role === '成员' && <select aria-label="预览状态" value={mode} onChange={event => {
        setMode(event.target.value);
        setAction('');
      }}>
        {['在线', '待确认', '过期提案', '离线'].map(label => <option key={label}>{label}</option>)}
      </select>}
    </div>
    {action && <p role="status">模拟操作 · {action}，未提交到服务器。</p>}
    {role === '投影' ? <Display view={publicData as PublicView} /> :
      role === '成员' ? <Console role="member" state={{ ...member, proposal }} elapsed={member.elapsed_ms} {...common} /> :
        <Console role="host" state={host.expected_snapshot} plan={host.plan} actorId="host"
          elapsed={host.expected_snapshot.elapsed_ms} {...common} />}
  </>;
}

function DesignSystemPreview() {
  return <div className="demo-grid">
    {['加载中', '空内容', '离线估计', '加载失败'].map((title, i) => <section className="xp-panel" key={title}>
      <h2>{title}</h2>
      <p className={i > 1 ? 'xp-alert' : 'xp-note'}>
        {['正在加载讲稿…', '暂无已审核的精简稿。', '显示上次同步的讲稿。', '无法连接，请检查网络后重试。'][i]}
      </p>
      {i === 2 && <button disabled>离线时无法确认</button>}
    </section>)}
  </div>;
}

function FlagDemo({ name }: { name: string }) {
  const [enabled, enable] = useState(false);
  const [failed, fail] = useState(false);
  return <section className="xp-panel">
    <h2>{name}</h2>
    <p>{!enabled ? '基础界面' : failed ? '已回退' : '已增强'}</p>
    <label><input type="checkbox" checked={enabled} onChange={e => enable(e.target.checked)} />启用</label>
    <button disabled={!enabled} onClick={() => fail(!failed)}>{failed ? '清除故障' : '模拟故障'}</button>
  </section>;
}

function Preview() {
  const [section, setSection] = useState(0);
  const [unmapped, setUnmapped] = useState(false);
  return <>
    <div className="simulation-banner">SIMULATION · 仅使用模拟数据，不连接房间或采集音频</div>
    <main className="room-shell room-dark experience">
      <h1>Rehearsal · 体验预览</h1>
      <nav className="demo-toolbar">{sections.map((name, index) =>
        <button key={name} aria-pressed={section === index} onClick={() => setSection(index)}>{name}</button>)}</nav>
      {section === 0 && <ConsolePreview />}
      {section === 1 && <ReplayStudio bundle={second} />}
      {section === 2 && <section className="xp-panel">
        <button aria-pressed={unmapped} onClick={() => setUnmapped(!unmapped)}>切换未对应版本</button>
        <ComparisonStudio key={String(unmapped)} first={first} second={unmapped ? unmappedData as ReplayBundle : second} />
      </section>}
      {section === 3 && <DesignSystemPreview />}
      {section === 4 && <div className="demo-grid">{['专业控制台', '复盘工作站', '跨轮对比'].map(name =>
        <FlagDemo key={name} name={name} />)}</div>}
    </main>
  </>;
}

createRoot(document.getElementById('root')!).render(<Preview />);
