import { useEffect, useState } from 'react';
import type { PlanRevision, Project, SessionSnapshot } from '../../../../packages/contracts/types';
import { api } from './api';
import { draftPayload, friendlyError, newMember, newPlan, newSegment, teamSample, variantNames } from './Workbench';
import './Setup.css';

export default function Setup({ token }: { token: string }) {
  const [plan, set] = useState<PlanRevision>();
  const [project, setProject] = useState('');
  const [editing, edit] = useState(true);
  const [dirty, mark] = useState(false);
  const [saved, remember] = useState(false);
  const [fullOnly, limit] = useState(false);
  const [busy, wait] = useState('');
  const [error, warn] = useState('');
  const [room, enter] = useState('');
  const [member, choose] = useState('');
  const [link, invite] = useState('');

  useEffect(() => {
    function leave(e: BeforeUnloadEvent) { e.preventDefault(); e.returnValue = true; }
    if (dirty || busy) window.addEventListener('beforeunload', leave);
    return () => window.removeEventListener('beforeunload', leave);
  }, [dirty, busy]);

  function change(next: PlanRevision) { mark(true); set(next); warn(''); }
  function start(sample: boolean) {
    if (dirty && !confirm('当前讲稿尚未保存，确定替换？')) return;
    const next = sample ? teamSample('') : newPlan('');
    if (!sample) next.members[0].display_name = '讲者 1';
    change(next);
  }
  async function run(label: string, action: () => Promise<void>) {
    if (busy) return;
    wait(label); warn('');
    try { await action(); }
    catch (e) { warn(label + '失败 · ' + friendlyError(e) + ' 请核对后重试。'); }
    finally { wait(''); }
  }
  function save(draft: PlanRevision) {
    void run('保存', async () => {
      const project_id = project || (await api<Project>('/projects', token,
        { title: draft.members.map(m => m.display_name).join(' / ').slice(0, 60) })).id;
      setProject(project_id);
      const payload = draftPayload({ ...draft, project_id });
      const result = saved
        ? await api<PlanRevision>('/plans/' + draft.id, token, payload, 'PATCH')
        : await api<PlanRevision>('/projects/' + project_id + '/plans', token, payload);
      set(result); mark(false); remember(true); edit(false); window.scrollTo(0, 0);
    });
  }
  function create(draft: PlanRevision) {
    const retry = draft.status === 'FROZEN';
    if (!retry && !confirm('确认定稿并建房？修改需要创建新版本。未审核的短稿不可使用。')) return;
    void run(retry ? '建房' : '定稿或建房', async () => {
      if (!retry) {
        set(await api<PlanRevision>('/plans/' + draft.id + '/freeze', token, { revision: draft.revision }));
        wait('建房');
      }
      // Each guided flow starts with its own new project. Recover a lost POST response.
      const existing = retry && (await api<SessionSnapshot[]>('/sessions', token)).find(s => s.plan_rev === draft.id);
      const result = existing || await api<SessionSnapshot>('/sessions', token,
        { plan_rev: draft.id, mode: 'REHEARSAL', source: 'REAL', record_audio: false });
      enter(result.session_id); choose(draft.members[0].id);
    });
  }
  const frozen = plan?.status === 'FROZEN';
  const steps = ['准备讲稿', '确认分工', '邀请开始'];
  const step = editing ? 0 : frozen ? 2 : 1;
  const diff = plan ? (plan.total_ms - plan.members.reduce((sum, m) => sum + m.target_ms, 0)) / 1000 : 0;
  const queue = plan?.segments.flatMap((s, i) => s.variants.filter(v => !fullOnly || v.kind === 'full')
    .map(v => ({ i, v, full: s.variants[0] }))) ?? [];
  const pending = queue.filter(x => x.v.status !== 'APPROVED');
  const current = pending[0];
  return <main className="setup">
    <nav>{steps.map((name, i) => <span key={name} aria-current={i === step ? 'step' : undefined}>{i+1} {name}</span>)}</nav>
    <h1>{steps[step]}</h1>
    <fieldset disabled={!!busy}>
    {editing && !saved && <>
      <p>用四人黑客松路演节选体验，或粘贴自己的讲稿。样稿按 10 分钟分配，请按讲速补充。</p>
      <button className="primary" onClick={() => start(true)}>四人样稿</button>
      <button onClick={() => start(false)}>空白讲稿</button>
    </>}
    {plan && !frozen && <>
      <div className="allocation">
        <label>总时长（秒）<input type="number" disabled={!editing} value={plan.total_ms/1000}
          onChange={e => change({...plan, total_ms: Number(e.target.value)*1000})}/></label>
        {plan.members.map((m, i) => <div key={m.id}>
          {editing ? <>
            <input aria-label={'讲者 '+(i+1)} value={m.display_name} onChange={e => {
              m.display_name = e.target.value; change({...plan});
            }}/>
            <input type="number" aria-label={'讲者 '+(i+1)+' 秒数'} value={m.target_ms/1000}
              onChange={e => { m.target_ms = Number(e.target.value)*1000; change({...plan}); }}/>
            {i > 0 && <button onClick={() => {
              const { members, segments } = structuredClone(plan);
              members.splice(i-1, 0, ...members.splice(i, 1));
              segments.splice(i-1, 0, ...segments.splice(i, 1));
              change({...plan, members, segments: segments.map((s, order) => ({...s, order}))});
            }}>上移</button>}
          </> : <>{m.display_name}<br/><b>{m.target_ms/1000} 秒</b></>}
        </div>)}
      </div>
      {editing ? <>
        <button onClick={() => {
          const m = newMember(60000);
          m.display_name = '讲者 ' + (plan.members.length+1);
          change({...plan, members: [...plan.members, m], segments: [...plan.segments, newSegment(m, plan.segments.length)]});
        }}>添加讲者</button>
        <b>{diff ? (diff > 0 ? '还差 ' : '超出 ') + Math.abs(diff) + ' 秒' : '时间已分配完'}</b>
        <button className="primary" disabled={!!diff || plan.members.some(m => !m.display_name.trim() || m.target_ms <= 0)}
          onClick={() => save(plan)}>保存并核对分工</button>
        {saved && <p>保存修改后，请重新审核。</p>}
        {plan.segments.map((s,i) => <article key={s.id}>
          <b>{plan.members[i].display_name}</b>
          {s.variants[0].blocks.map(b => <label key={b.id}>{b.claim_id ? '必讲 · 同步至短稿和论点' : '讲稿'}
            <textarea value={b.text} onChange={e => {
              for (const v of s.variants) for (const item of v.blocks) if (item.id === b.id) item.text = e.target.value;
              const claim = plan.claims.find(c => c.id === b.claim_id);
              if (claim) claim.text = e.target.value;
              change(structuredClone(plan));
            }}/>
          </label>)}
        </article>)}
      </> : <>
        <b>已审核 {queue.length-pending.length} / {queue.length}</b>
        <button onClick={() => edit(true)}>修改分工与讲稿</button>
        {plan.segments.some(s => s.variants.length > 1) ? <label>
          <input type="checkbox" checked={fullOnly} onChange={e => limit(e.target.checked)}/>只核对完整稿，跳过未审短稿
        </label> : <p>只有完整稿，可以排练，无法自动精简。</p>}
        {current && <article>
          <h2>{plan.members[current.i].display_name} · {variantNames[current.v.kind]}</h2>
          {current.full.blocks.map(b => current.v.blocks.some(t => t.id === b.id)
            ? <p key={b.id}>{b.claim_id && <b>必留　</b>}{b.text}</p>
            : <p key={b.id}>省略　<del>{b.text}</del></p>)}
          <button className="primary" onClick={() => run('审核', async () => {
            set(await api<PlanRevision>('/plans/' + plan.id + '/review', token, {variant_ids:[current.v.id]}));
          })}>确认本稿</button>
        </article>}
        <button disabled={!!current} onClick={() => create(plan)}>定稿并建房</button>定稿后修改需新版本
      </>}
    </>}
    {frozen && !room && !busy && <><p>已定稿，尚未确认房间。</p><button onClick={() => create(plan)}>重试建房</button></>}
    {room && plan && <>
      <p>房间已建好。未开启录音，可手动计时。一次性链接请私发给对应队友。</p>
      <select aria-label="邀请讲者" value={member} onChange={e => {choose(e.target.value); invite('');}}>
        {plan.members.map(m => <option key={m.id} value={m.id}>{m.display_name}</option>)}
      </select>
      <button onClick={() => run('邀请', async () => {
        invite('');
        const result = await api<{code:string}>('/sessions/'+room+'/invites',token,{role:'MEMBER',member_id:member});
        invite(location.origin+'/join#'+new URLSearchParams({room,code: result.code}));
      })}>生成一次性邀请</button>
      {link && <input aria-label="邀请链接" readOnly value={link} onFocus={e => e.target.select()}/>}
      <p><a className="button primary" href={'/sessions/'+room+'/host'}>进入主持台</a></p>
    </>}
    </fieldset>
    {busy && <p role="status">正在{busy}…</p>}
    {error && <p role="alert">{error}</p>}
    <a href={project ? '/projects/'+project : '/projects'}>已有项目与高级编辑</a>
  </main>;
}
