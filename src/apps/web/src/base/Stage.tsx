import { useEffect, useState, type ComponentProps } from 'react';
import type { PlanRevision, Project, ReplayBundle, SessionSnapshot, Variant } from '../../../../packages/contracts/types';
import { api, formatClock, message, uid } from './api';
import { draftPayload, newMember, newPlan, newSegment } from './Workbench';
import { BaseProposal } from './HostActions';
import { phaseLabel } from './connection';
import './stage.css';

declare const __PITCH_COUNTS__: number[];
import { parts, example } from './pitchText';
function pitch() {
  const plan = newPlan('');
  plan.total_ms = 120000;
  plan.members = parts.map(([display_name], i) => ({ ...newMember([35000, 55000, 30000][i]), display_name }));
  plan.slides = parts.map(([, public_title], order) => ({ id: uid(), order, public_title, asset_ref: null }));
  plan.claims = parts.map(([, , text]) => ({ id: uid(), text, mandatory: true, weight: 10,
    requires: [], evidence_ref: null, critical_tokens: [] }));
  plan.claims[2].requires.push(plan.claims[1].id);
  plan.segments = plan.members.map((m, i) => {
    const seg = newSegment(m, i);
    seg.slide_ids = [plan.slides[i].id];
    seg.claim_ids = [plan.claims[i].id];
    const full = seg.variants[0];
    const core = { ...full.blocks[0], claim_id: plan.claims[i].id, text: plan.claims[i].text };
    full.blocks = [core];
    if (i === 1) {
      seg.variants.push({ ...full, id: uid(), kind: 'short', blocks: [{ ...core }] });
      full.blocks.unshift({ ...core, id: uid(), claim_id: null, text: example });
    }
    return seg;
  });
  return draftPayload(plan);
}

const words = (v: Variant) => v.blocks.map(b => b.text).join('');
export function isPitch(plan: PlanRevision) {
  return plan.segments.length === 3 && plan.members.length === 3 && plan.slides.length === 3 &&
    parts.every(([name, title, text], i) => plan.members[i].display_name === name &&
      plan.slides[i].public_title === title && plan.segments[i].speaker_id === plan.members[i].id &&
      words(plan.segments[i].variants[0]) === (i === 1 ? example : '') + text) &&
    plan.segments[1].variants.some(v => v.kind === 'short' && v.status === 'APPROVED' && words(v) === parts[1][2]);
}

function Engineering() {
  const [server, web, unit, integration, browser, packages, plugins] = __PITCH_COUNTS__;
  return <details className="st-engine">
    <summary>工程拆解　·　{server} 个服务端文件　/　{web} 个前端文件　/　{packages + plugins} 个基础包与插件文件　/　{unit + integration + browser} 个测试文件</summary>
    <div className="st-columns">
      <section><b>01　稿件与约束</b><p>编译稿件，校验换人顺序、必讲句和前置论点。定稿后生成独立版本。</p><code>packages/script-compiler</code></section>
      <section><b>02　提案与确认</b><p>服务端核对角色、状态版本和确认人。双方同意才提交预算和稿件变化。</p><code>packages/session-core</code></section>
      <section><b>03　同步与复盘</b><p>通过 WebSocket 分发不同角色可见的内容，复盘按事件顺序还原决定。</p><code>rehearsal/projection.py · replay.py</code></section>
    </div>
    <p>构建时统计 src 下 apps/server/rehearsal、packages、plugins 的 .py，apps/web/src 的 .ts 和 .tsx，以及 tests 下的 test_*.py 文件。单元 {unit} · 集成 {integration} · 端到端 {browser}。文件数不代表通过数或工时。</p>
  </details>;
}

export function StageStart({ token }: {token: string}) {
  const [plan] = useState(pitch);
  const [busy, setBusy] = useState(false);
  const [error, warn] = useState('');
  async function launch(director: boolean) {
    setBusy(true);
    try {
      const project = await api<Project>('/projects', token, { title: '现场路演 · Rehearsal' });
      const draft = await api<PlanRevision>('/projects/' + project.id + '/plans', token, { ...plan, project_id: project.id });
      const path = '/plans/' + draft.id;
      const reviewed = await api<PlanRevision>(path + '/review', token, {
        variant_ids: draft.segments.flatMap(s => s.variants.map(v => v.id)),
      });
      if (!isPitch(reviewed)) throw Error('稿件与预览不一致，请在项目工作台核对。');
      await api(path + '/freeze', token, { revision: reviewed.revision });
      const room = await api<SessionSnapshot>('/sessions', token, {
        plan_rev: draft.id, mode: 'REHEARSAL', source: director ? 'SIMULATION' : 'REAL', record_audio: false,
      });
      location.assign('/sessions/' + room.session_id + '/host?stage');
    } catch (e) {
      warn(message(e) + ' 请在项目工作台或演讲会话中核对已保存的进度。');
      setBusy(false);
    }
  }
  return <main className="stage">
    <div className="st-banner"><div><small>REHEARSAL　 /　现场路演</small>
      <h1>借你 15 秒，可以吗？</h1>
      <p>总控能在同一屏操作主持、三位讲者和投影。切换视角，亲手决定下一段用哪版稿。</p></div>
      <strong>02:00<small>三人接力　/　手动计时</small></strong></div>
    <div className="st-columns">{parts.map(([name, , text], i) =>
      <section key={name}><small>0{i+1}　 /　{formatClock(plan.members[i].target_ms)}</small>
        <h2>{name}</h2>{i === 1 && <p className="st-cut">{example}</p>}<p>{text}</p>
        {i === 1 && <b>精简稿仅删去上方标色的例子</b>}</section>)}</div>
    <div className="st-row"><a href="/director.html">免登录多角色体验</a>
      <a href="/director.html" download="Rehearsal.html">下载分享版 HTML</a></div>
    <p>以下两种建房方式均确认以上 3 份完整稿和 1 份精简稿，创建项目并保存历史。默认不开麦。</p>
    <div className="st-row"><button className="primary" disabled={busy} onClick={() => launch(true)}>审核并进入总控</button>
      <span>单人操作全部角色 · 服务端演示房</span>
      <button disabled={busy} onClick={() => launch(false)}>审核并定稿建房</button>
      <span>真实协作 · 各自受邀加入</span></div>
    {error && <p role="alert">{error}</p>}<Engineering/>
  </main>;
}

function DecisionLog({ path, token }: {path: string; token: string}) {
  const [data, setData] = useState<ReplayBundle>();
  const [error, warn] = useState('');
  useEffect(() => {
    api<ReplayBundle>(path+'/replay',token).then(setData).catch(e => warn(message(e)));
  }, [path, token]);
  if (!data) return <p>{error || '正在读取复盘…'}</p>;
  return <div className="st-log"><small>服务器记录　/　共 {data.events.length} 个事件</small>
    <h2>提案与交接</h2>
    {data.events.map(e => {
      const label = e.type === 'schedule.applied' ? '确认调整，新预算已生效' :
        e.type === 'proposal.changed' ? ({PENDING:'提出调整', PARTIALLY_ACKED:'已确认，等待另一方', APPLIED:'双方已确认',
          WITHDRAWN:'已撤回', EXPIRED:'已过期', REJECTED:'已拒绝', DRAFT:'草稿'})[e.payload.proposal.status] :
        e.type === 'speaker.changed' ? '交给' + (data.plan.members.find(m => m.id === e.payload.speaker_id)?.display_name ?? '下一位') :
        e.type === 'session.phase' ? phaseLabel[e.payload.phase] : '';
      if (!label) return null;
      const proposal = e.type === 'schedule.applied' || e.type === 'proposal.changed' ? e.payload.proposal : null;
      const actor = e.actor_id === 'host' ? '主持' : e.actor_id && proposal?.required_actor_ids.includes(e.actor_id)
        ? '讲者' : '';
      return <a key={e.seq} href={path+'/replay#event-'+e.seq}>
        <time>{formatClock(e.t_session_ms)}</time> #{e.seq}　{actor} {label} ↗</a>;
    })}
  </div>;
}

type Props = ComponentProps<typeof BaseProposal> & {connected: boolean; notice: string};
export function StageRoom(props: Props) {
  const { state: s, plan, disabled, dispatch, access, connected, notice } = props;
  const [link, setLink] = useState('');
  const [error, warn] = useState('');
  const [issuing, wait] = useState(false);
  const path = '/sessions/' + s.session_id;
  const mid = plan.segments[1];
  const speaker = mid.speaker_id;
  const brief = mid.variants.find(v => v.kind === 'short')!;
  const shortened = s.selected_variants[mid.id] === brief.id;
  const ready = s.phase === 'READY';
  const live = s.phase === 'RUNNING';
  const ended = s.phase === 'ENDED' || s.phase === 'ABORTED';
  const status = s.proposal?.status;
  const pending = status === 'PENDING' || status === 'PARTIALLY_ACKED';
  const current = plan.segments.findIndex(seg => seg.id === s.cursor);
  const next = plan.segments[current + 1];
  const nextName = plan.members[current + 1]?.display_name;
  const outcome = status && ({ APPLIED:'已应用', REJECTED:'已拒绝', WITHDRAWN:'已撤回', EXPIRED:'已过期',
    DRAFT:'草稿', PENDING:'待确认', PARTIALLY_ACKED:'等待另一方' })[status];
  async function invite(role: 'MEMBER' | 'DISPLAY') {
    wait(true); warn(''); setLink('');
    try {
      const {code} = await api<{code:string}>(path + '/invites', access.token,
        {role, member_id: role === 'MEMBER' ? speaker : null});
      setLink(location.origin + '/join#' + new URLSearchParams({room:s.session_id, code}));
    } catch (e) { warn(message(e)); } finally { wait(false); }
  }
  function propose() {
    return dispatch('proposal.create', { kind:'MANUAL_BUDGET',
      budget_ms:{ ...s.budget_ms, [speaker]:s.budget_ms[speaker] - 15000 },
      reserve_ms:s.reserve_ms + 15000, selected_variants:{ ...s.selected_variants, [mid.id]:brief.id },
      reason:'主持提议删去倒计时的例子，转入 15 秒预留。实际用时待复盘。' });
  }
  return <main className="stage">
    <div className="st-banner"><div><small>{connected ? '已同步' : '同步中断'}　 /　事件 #{s.seq}　 /　状态版本 {s.state_rev}</small>
      <h1>{ended ? '本场已结束' : ready ? '把选择交给讲者' : !live ? '路演已暂停' : pending ? '讲者愿意删掉例子吗？' :
        shortened ? '例子已删，必讲句保留' : '借你 15 秒，可以吗？'}</h1>
      <span className="stage-result">{outcome && outcome + '　·　'}讲者现用{shortened ? '精简稿' : '完整稿'}　/　团队预留 {formatClock(s.reserve_ms)}</span></div>
      <strong>{formatClock(s.elapsed_ms)}<small>已用时间　/　02:00</small></strong></div>
    {(notice || error) && <p role="alert">{notice || error}</p>}
    <div className="st-grid">
      <section>
        <div className="st-budgets">{plan.members.map(m => <div key={m.id} data-active={s.active_speaker === m.id}>
          {m.display_name}　{formatClock(s.budget_ms[m.id])}</div>)}</div>
        {!ended && <details open={ready && s.source !== 'SIMULATION'} onToggle={e => { if (!e.currentTarget.open) setLink(''); }}><summary>连接讲者和投影</summary>
          <p>分别邀请两个角色，在各自设备或新窗口点「加入房间」。仅本机地址请用新窗口。链接仅私发给对应角色。</p>
          <div className="st-row">{(['MEMBER','DISPLAY'] as const).map(role =>
            <button key={role} disabled={disabled || issuing} onClick={() => invite(role)}>邀请{role === 'MEMBER' ? '讲者' : '投影'}</button>)}</div>
          {link && <div className="st-row"><input aria-label="一次性链接" readOnly value={link} onFocus={e => e.target.select()}/>
            <a href={link} target="_blank" rel="noreferrer noopener" onClick={() => setTimeout(() => setLink(''), 0)}>新窗口加入 ↗</a></div>}
        </details>}
        {!ready && <><h2>讲者稿件</h2>
          {shortened ? <del>{example}</del> : <p className="st-cut">{example}</p>}
          <p><b>必讲　</b>{parts[1][2]}</p></>}
        {live && !pending && next && current >= 0 && (status || current > 0) &&
          <div className="st-row">{s.active_speaker === next.speaker_id ?
            <button className="primary" disabled={disabled} onClick={() => dispatch('cursor.set',
              {segment_id:next.id, reason:'主持切换路演段落'})}>进入{nextName}段落</button> :
            <button disabled={disabled} onClick={() => dispatch('speaker.set',
              {speaker_id:next.speaker_id, reason:'主持确认路演交接'})}>交给{nextName}</button>}</div>}
        {!ended && <div className="st-row">
          {ready && <button className="primary" disabled={disabled} onClick={() => {
            setLink(''); void dispatch('session.start',{speaker_id:plan.members[0].id, segment_id:plan.segments[0].id});
          }}>开始路演</button>}
          {live && !pending && !shortened && s.active_speaker !== speaker && !s.started_segments.includes(mid.id) &&
            <button className="primary" disabled={disabled || s.budget_ms[speaker]<15000} onClick={propose}>提议缩短 15 秒</button>}
          {!ready && !pending && <><button disabled={disabled} onClick={() => dispatch(live ? 'session.pause':'session.resume')}>{live ? '暂停':'继续'}</button>
            <button disabled={disabled} onClick={() => confirm('结束并保存本场复盘？') && dispatch('session.end')}>结束并保存</button></>}
        </div>}
        {ended && <div className="st-row"><a className="button primary" href={path+'/replay'}>查看事件复盘</a><a href="/stage">再来一场</a></div>}
      </section>
      <section>{ended ? <DecisionLog path={path} token={access.token}/> : pending ? <BaseProposal {...props}/> : <>
        <small>主持提示　 /　{ready ? '开场' : '现场选择'}</small>
        <h2>{ready ? s.source === 'SIMULATION' ? '一人操作多个席位' : '请评委坐到讲者席' : status ? '按现行稿接力' : '让观众看到公开页'}</h2>
        <p>{ready ? s.source === 'SIMULATION' ? '直接开始路演并提议缩短。主持确认后，点顶部「讲者」决定是否接受，再回到主持席。' : parts[0][2] : current === 2 ? parts[2][2] : status ?
          '交接时先切换发言人，再进入对应段落。预留时间是计划值，实际用时待复盘。' :
          '先切换投影，再提议删例子。请主持和讲者在 15 秒内分别决定，超时保留原稿。'}</p>
        {plan.slides.map((slide,i) => <button className="st-slide" key={slide.id} aria-pressed={s.slide_id === slide.id}
          aria-label={'公开第 '+(i+1)+' 页'} disabled={disabled || !live}
          onClick={() => dispatch('slide.set',{slide_id:slide.id})}>0{i+1}　{slide.public_title}</button>)}
      </>}</section>
    </div>
    <Engineering/>
    <div className="st-row"><a href={path+'/host'}>完整主持台 · 换人、跟稿与音频</a><a href={'/projects/'+plan.project_id}>查看定稿与依赖</a></div>
  </main>;
}
