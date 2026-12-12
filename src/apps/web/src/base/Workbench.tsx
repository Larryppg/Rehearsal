import { useEffect, useState, type FormEvent, type ReactNode } from 'react';
import type {
  Block, Claim, Language, Member, Mode, PlanRevision, Project,
  Segment, SessionSnapshot, Variant,
} from '../../../../packages/contracts/types';
import { api } from './api';
import './workbench.css';

interface WorkbenchProps {
  token: string;
  projectId?: string;
  onOpenSession: (id: string) => void;
}

export const variantNames: Record<Variant['kind'], string> = {
  full: '完整稿', short: '精简稿', minimal: '极简稿', skip: '跳过',
};

function id(): string {
  return Array.from(crypto.getRandomValues(new Uint8Array(16)),
    (byte) => byte.toString(16).padStart(2, '0')).join('');
}

function newBlock(): Block {
  return { id: id(), text: '', claim_id: null, units: { zh: 0, en: 0 } };
}

function newVariant(kind: Variant['kind'], blocks: Block[]): Variant {
  return { id: id(), kind, blocks, status: 'DRAFT', reviewed_by: null, reviewed_at: null, transition: '' };
}

export function newMember(target_ms: number): Member {
  return {
    id: id(), display_name: '', aliases: [], target_ms, min_ms: 0,
    pace_prior: { zh: 220, en: 130 }, comfortable_max: { zh: 253, en: 149.5 },
  };
}

export function newSegment(speaker: Member, order: number): Segment {
  return {
    id: id(), order, speaker_id: speaker.id, slide_ids: [], claim_ids: [],
    variants: [newVariant('full', [newBlock()])],
  };
}

export function newPlan(projectId: string): PlanRevision {
  const total_ms = 300_000;
  const member = newMember(total_ms);
  return {
    id: id(), project_id: projectId, revision: 1, language: 'zh', total_ms,
    status: 'DRAFT', members: [member], segments: [newSegment(member, 0)],
    slides: [], claims: [], handoffs: [],
  };
}

export function teamSample(projectId: string): PlanRevision {
  const rows = [
    ['A · 开场', 150, '', '自习室里明明有空位，预约页面却显示已满。我们希望把空位还给正在找座位的人。'],
    ['B · 方案', 150, '小林背着电脑跑了三层楼。靠窗的座位一直空着，他却等不到预约名额。', '预约开始后 10 分钟内未签到，系统会自动释放座位。'],
    ['C · 演示', 180, '先看看楼层筛选和常用座位收藏，再打开座位详情。', '刚才的签到期限已过，座位重新开放。现在下一位同学可以预约了。'],
    ['D · 结论', 120, '感谢参与访谈和试用的每一位同学。', '我们建议先在一间自习室试点，用座位实际使用率检验效果。'],
  ] as const;
  const members = rows.map(([display_name, seconds]) => ({ ...newMember(seconds * 1000), display_name }));
  const claims = rows.map(([, , , text]): Claim => ({
    id: id(), text, mandatory: true, requires: [], weight: 10, evidence_ref: null,
    critical_tokens: text.includes('未签到') ? ['10', '未签到'] : [],
  }));
  claims[2].requires.push(claims[1].id);
  const segments = rows.map(([, , intro, text], i) => {
    const core = { ...newBlock(), text, claim_id: claims[i].id };
    const full = newVariant('full', intro ? [{ ...newBlock(), text: intro }, core] : [core]);
    return { ...newSegment(members[i], i), claim_ids: [claims[i].id],
      variants: intro ? [full, newVariant('short', [{ ...core }])] : [full] };
  });
  return { ...newPlan(projectId), total_ms: 600000, members, claims, segments };
}

function seconds(ms: number): number {
  return ms / 1000;
}

function milliseconds(value: number): number {
  return Number.isFinite(value) ? Math.round(value * 1000) : 0;
}

export function draftPayload(plan: PlanRevision): PlanRevision {
  const handoffs = plan.segments.flatMap((segment, index) => {
    const previous = plan.segments[index - 1];
    if (!previous || previous.speaker_id === segment.speaker_id) return [];
    const existing = plan.handoffs.find((entry) => entry.from_id === previous.speaker_id &&
      entry.to_id === segment.speaker_id && entry.next_segment_id === segment.id);
    return [existing ?? {
      from_id: previous.speaker_id, to_id: segment.speaker_id,
      next_segment_id: segment.id, anchors: [],
    }];
  });
  return { ...plan, status: 'DRAFT', handoffs };
}

function cleanClaims(plan: PlanRevision, removed: Set<string>): PlanRevision {
  return {
    ...plan,
    claims: plan.claims.filter((claim) => !removed.has(claim.id)).map((claim) => ({
      ...claim, requires: claim.requires.filter((required) => !removed.has(required)),
    })),
  };
}

export function friendlyError(error: unknown): string {
  const message = error instanceof Error ? error.message : '';
  if (message.includes('exceeds target budget')) return '最低预算不能超过成员的目标预算。';
  if (message.includes('empty block text')) return '请补全每个讲稿文本块，或删除空白文本块。';
  if (message.includes('earlier prerequisite')) return '前置论点必须出现在其依赖论点之前。请核对段落及文本块顺序。';
  if (message.includes('unknown slide')) return '有论点或段落引用了不存在的公开页。';
  if (message.includes('critical token')) return '讲稿缺少已标记的关键字词或数字，请对照论点后重新审核。';
  if (message.includes('mandatory claim')) return '该分支缺少必讲论点，无法审核。';
  if (message.includes('ambiguous name')) return '成员姓名和别名需要能区分不同成员。';
  return message || '请求未完成，请重试。';
}

function Field({ label, children }: { label: string; children: ReactNode }) {
  return <label className="wb-field"><span>{label}</span>{children}</label>;
}

function budgetText(ms: number): string {
  return seconds(ms).toLocaleString('zh-CN', { maximumFractionDigits: 3 }) + ' 秒';
}

function MemberEditor({ member, index, removable, onChange, onRemove }: {
  member: Member;
  index: number;
  removable: boolean;
  onChange: (member: Member) => void;
  onRemove: () => void;
}) {
  const label = '成员 ' + (index + 1);
  return <div className="wb-member">
    <Field label={label + ' 姓名'}>
      <input maxLength={80} value={member.display_name}
        onChange={(event) => onChange({ ...member, display_name: event.target.value })} />
    </Field>
    <div className="wb-pair">
      <Field label={label + ' 目标（秒）'}>
        <input type="number" min={0} max={14400} step={0.001} value={seconds(member.target_ms)}
          onChange={(event) => onChange({ ...member, target_ms: milliseconds(event.target.valueAsNumber) })} />
      </Field>
      <Field label={label + ' 最低（秒）'}>
        <input type="number" min={0} max={14400} step={0.001} value={seconds(member.min_ms)}
          onChange={(event) => onChange({ ...member, min_ms: milliseconds(event.target.valueAsNumber) })} />
      </Field>
    </div>
    <details className="wb-details">
      <summary>发言人别名</summary>
      <Field label={'别名（每行一个）'}>
        <textarea rows={2} value={member.aliases.join('\n')}
          onChange={(event) => onChange({ ...member, aliases: event.target.value.split('\n') })} />
      </Field>
    </details>
    <button type="button" className="wb-text-button" onClick={onRemove} disabled={!removable}
      aria-label={'移除' + label} title={removable ? undefined : '请先将该成员的段落分给其他成员'}>移除</button>
  </div>;
}

function ClaimEditor({ claim, index, earlierClaims, slides, onChange, onRemove }: {
  claim: Claim;
  index: number;
  earlierClaims: Claim[];
  slides: PlanRevision['slides'];
  onChange: (claim: Claim) => void;
  onRemove: () => void;
}) {
  const prerequisites = earlierClaims.filter((item) => item.id !== claim.id);
  return <div className="wb-claim">
    <Field label={'论点 ' + (index + 1)}>
      <textarea rows={2} maxLength={20000} value={claim.text}
        onChange={(event) => onChange({ ...claim, text: event.target.value })} />
    </Field>
    <label className="wb-check">
      <input type="checkbox" checked={claim.mandatory}
        onChange={(event) => onChange({ ...claim, mandatory: event.target.checked })} />必讲
    </label>
    <details className="wb-details">
      <summary>依赖和关键字词</summary>
      <Field label="关键字词（每行一个）">
        <textarea rows={2} value={claim.critical_tokens.join('\n')}
          onChange={(event) => onChange({ ...claim, critical_tokens: event.target.value.split('\n') })} />
      </Field>
      <Field label="论点权重">
        <input type="number" value={claim.weight} min={1} max={100}
          onChange={(event) => onChange({ ...claim, weight: event.target.valueAsNumber || 1 })} />
      </Field>
      {slides.length > 0 && <Field label="证据页">
        <select value={claim.evidence_ref ?? ''}
          onChange={(event) => onChange({ ...claim, evidence_ref: event.target.value || null })}>
          <option value="">不关联</option>
          {slides.map((slide) => <option key={slide.id} value={'slide:' + slide.id}>
            {slide.order + 1} · {slide.public_title || '未命名'}
          </option>)}
        </select>
      </Field>}
      {prerequisites.length > 0 && <fieldset className="wb-bare">
        <legend>前置论点</legend>
        {prerequisites.map((item) => <label key={item.id} className="wb-check">
          <input type="checkbox" checked={claim.requires.includes(item.id)} onChange={(event) => onChange({
            ...claim, requires: event.target.checked
              ? [...claim.requires, item.id] : claim.requires.filter((key) => key !== item.id),
          })} />
          <span>{item.text || '未填写论点'}</span>
        </label>)}
      </fieldset>}
    </details>
    <button className="wb-text-button" type="button" onClick={onRemove}
      aria-label={'移除论点 ' + (index + 1)}>移除</button>
  </div>;
}

export default function Workbench({ token, projectId, onOpenSession }: WorkbenchProps) {
  const [projects, setProjects] = useState<Project[]>([]);
  const [project, setProject] = useState(projectId ?? '');
  const [projectTitle, setProjectTitle] = useState('');
  const [sampleId, setSampleId] = useState('');
  const [plans, setPlans] = useState<PlanRevision[]>([]);
  const [draft, setDraft] = useState<PlanRevision | null>(null);
  const [savedId, setSavedId] = useState<string>();
  const [segmentId, setSegmentId] = useState('');
  const [variantId, setVariantId] = useState('');
  const [variantKind, setVariantKind] = useState<Exclude<Variant['kind'], 'full'>>('short');
  const [dirty, setDirty] = useState(false);
  const [loading, setLoading] = useState(true);
  const [loadingPlans, setLoadingPlans] = useState(false);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [mode, setMode] = useState<Mode>('REHEARSAL');

  function openPlan(plan: PlanRevision, saved: boolean) {
    setDraft(plan);
    setSavedId(saved ? plan.id : undefined);
    setSegmentId(plan.segments[0]?.id ?? '');
    setVariantId('');
    setDirty(!saved);
  }

  useEffect(() => {
    let ignore = false;
    setLoading(true);
    api<Project[]>('/projects', token).then((list) => {
      if (!ignore) setProjects(list);
    }).catch((cause: unknown) => {
      if (!ignore) setError(friendlyError(cause));
    }).finally(() => {
      if (!ignore) setLoading(false);
    });
    return () => { ignore = true; };
  }, [token]);

  useEffect(() => {
    if (!project) return;
    let ignore = false;
    setLoadingPlans(true);
    api<PlanRevision[]>('/projects/' + encodeURIComponent(project) + '/plans', token).then((list) => {
      if (ignore) return;
      const ordered = [...list].sort((a, b) => b.revision - a.revision);
      setPlans(ordered);
      if (ordered.length === 0) openPlan(project === sampleId ? teamSample(project) : newPlan(project), false);
      else openPlan(ordered[0], true);
    }).catch((cause: unknown) => {
      if (!ignore) setError(friendlyError(cause));
    }).finally(() => {
      if (!ignore) setLoadingPlans(false);
    });
    return () => { ignore = true; };
  }, [project, token, sampleId]);

  const active = draft?.segments.find((segment) => segment.id === segmentId);
  const selectedVariant = active?.variants.find((variant) => variant.id === variantId)
    ?? active?.variants.find((variant) => variant.kind === 'full');
  const frozen = draft?.status === 'FROZEN';
  const fullReviewed = draft?.segments.every((segment) =>
    segment.variants.some((variant) => variant.kind === 'full' && variant.status === 'APPROVED'));
  const allocated = draft?.members.reduce((sum, member) => sum + member.target_ms, 0) ?? 0;
  const savingState = pending || loadingPlans;
  const editable = Boolean(draft && !frozen && !savingState);
  const currentProject = projects.find((item) => item.id === project);
  const localClaims = draft?.claims.filter((claim) => active?.claim_ids.includes(claim.id)) ?? [];

  function change(next: PlanRevision) {
    setDraft(next);
    setDirty(true);
    setNotice('');
  }

  function changeSegment(next: Segment) {
    if (draft) change({ ...draft, segments: draft.segments.map((segment) => segment.id === next.id ? next : segment) });
  }

  function changeVariant(next: Variant) {
    if (active) changeSegment({
      ...active, variants: active.variants.map((variant) => variant.id === next.id ? next : variant),
    });
  }

  function remember(plan: PlanRevision) {
    setDraft(plan);
    setSavedId(plan.id);
    setDirty(false);
    setPlans((all) => [plan, ...all.filter((item) => item.id !== plan.id)].sort((a, b) => b.revision - a.revision));
  }

  async function act(callback: () => Promise<void>) {
    setError('');
    setNotice('');
    setPending(true);
    try {
      await callback();
    } catch (cause) {
      setError(friendlyError(cause));
    } finally {
      setPending(false);
    }
  }

  function chooseProject(next: string) {
    if (next === project || (dirty && !window.confirm('放弃此草稿中未保存的修改？'))) return;
    setError('');
    setNotice('');
    setPlans([]);
    setDraft(null);
    setDirty(false);
    setProject(next);
  }

  function createProject(event: FormEvent, sample = false) {
    event.preventDefault();
    const title = sample ? '四人路演 · 图书馆座位预约' : projectTitle.trim();
    if (!title) return;
    if (dirty && !window.confirm('放弃当前草稿中未保存的修改并创建项目？')) return;
    void act(async () => {
      const created = await api<Project>('/projects', token, { title });
      setProjects((list) => [created, ...list]);
      if (sample) {
        setSampleId(created.id);
        setNotice('已填入四人讲稿片段 · 10 分钟预算。请补充内容后保存，逐段审核完整稿与精简稿。');
      } else setProjectTitle('');
      setPlans([]);
      setDraft(null);
      setDirty(false);
      setProject(created.id);
    });
  }

  function saveDraft() {
    if (!draft || frozen) return;
    if (allocated !== draft.total_ms) {
      setError('成员目标预算的合计必须等于总时长。当前合计 ' + budgetText(allocated) + '。');
      return;
    }
    if (draft.total_ms < 1000 || draft.total_ms > 14_400_000) {
      setError('总时长需在 1 秒至 4 小时之间。');
      return;
    }
    if (draft.members.some((member) => !member.display_name.trim())) {
      setError('请填写所有成员的姓名。');
      return;
    }
    const payload = draftPayload({
      ...draft,
      members: draft.members.map((member) => ({
        ...member, display_name: member.display_name.trim(), aliases: member.aliases.map((alias) => alias.trim()).filter(Boolean),
      })),
      claims: draft.claims.map((claim) => ({
        ...claim, critical_tokens: claim.critical_tokens.map((item) => item.trim()).filter(Boolean),
      })),
    });
    void act(async () => {
      const stored = savedId
        ? await api<PlanRevision>('/plans/' + encodeURIComponent(savedId), token, payload, 'PATCH')
        : await api<PlanRevision>('/projects/' + encodeURIComponent(project) + '/plans', token, payload);
      remember(stored);
      setNotice('草稿已保存。请逐段审核完整稿。');
    });
  }

  function reviewVariant() {
    if (!savedId || !selectedVariant || dirty || frozen) return;
    void act(async () => {
      const reviewed = await api<PlanRevision>('/plans/' + encodeURIComponent(savedId) + '/review', token,
        { variant_ids: [selectedVariant.id] });
      remember(reviewed);
      setNotice(variantNames[selectedVariant.kind] + '已审核。');
    });
  }

  function freeze() {
    if (!draft || !savedId || dirty || !fullReviewed || frozen) return;
    if (!window.confirm('冻结版本后可以创建房间。后续修改需创建新版本。确定继续？')) return;
    void act(async () => {
      const ready = await api<PlanRevision>('/plans/' + encodeURIComponent(savedId) + '/freeze', token,
        { revision: draft.revision });
      remember(ready);
      setNotice('版本已冻结，可以创建房间。');
    });
  }

  function startRoom() {
    if (!draft || !frozen) return;
    void act(async () => {
      const session = await api<SessionSnapshot>('/sessions', token, {
        plan_rev: draft.id, mode, source: 'REAL', record_audio: false,
      });
      onOpenSession(session.session_id);
    });
  }

  function addSegment() {
    if (!draft) return;
    const segment = newSegment(draft.members[0], draft.segments.length);
    change({ ...draft, segments: [...draft.segments, segment] });
    setSegmentId(segment.id);
    setVariantId('');
  }

  function moveSegment(direction: number) {
    if (!draft || !active) return;
    const target = active.order + direction;
    if (target < 0 || target >= draft.segments.length) return;
    const segments = [...draft.segments];
    [segments[target], segments[active.order]] = [segments[active.order], segments[target]];
    change({ ...draft, segments: segments.map((segment, order) => ({ ...segment, order })) });
  }

  function removeSegment() {
    if (!draft || !active || draft.segments.length < 2) return;
    if (!window.confirm('移除此段讲稿及其论点？')) return;
    const cleaned = cleanClaims(draft, new Set(active.claim_ids));
    const remaining = cleaned.segments.filter((segment) => segment.id !== active.id)
      .map((segment, order) => ({ ...segment, order }));
    change({ ...cleaned, segments: remaining });
    setSegmentId(remaining[Math.min(active.order, remaining.length - 1)].id);
    setVariantId('');
  }

  function addClaim() {
    if (!draft || !active) return;
    const full = active.variants.find((variant) => variant.kind === 'full');
    if (!full) return;
    const unassigned = full.blocks.find((block) => block.claim_id === null);
    const claim: Claim = {
      id: id(), text: unassigned?.text ?? '', mandatory: false, weight: 10,
      requires: [], evidence_ref: null, critical_tokens: [],
    };
    const blocks = unassigned
      ? full.blocks.map((block) => block === unassigned ? { ...block, claim_id: claim.id } : block)
      : [...full.blocks, { ...newBlock(), claim_id: claim.id }];
    const segment = {
      ...active, claim_ids: [...active.claim_ids, claim.id],
      variants: active.variants.map((variant) => variant === full ? { ...full, blocks } : variant),
    };
    change({
      ...draft, claims: [...draft.claims, claim],
      segments: draft.segments.map((item) => item.id === active.id ? segment : item),
    });
  }

  function removeClaim(claimId: string) {
    if (!draft || !active) return;
    const cleaned = cleanClaims(draft, new Set([claimId]));
    const segments = cleaned.segments.map((segment) => segment.id === active.id ? {
      ...segment, claim_ids: segment.claim_ids.filter((key) => key !== claimId),
      variants: segment.variants.map((variant) => ({
        ...variant, blocks: variant.blocks.map((block) => block.claim_id === claimId ? { ...block, claim_id: null } : block),
      })),
    } : segment);
    change({ ...cleaned, segments });
  }

  function addVariant() {
    if (!active) return;
    const full = active.variants.find((variant) => variant.kind === 'full');
    if (!full) return;
    const variant = newVariant(variantKind,
      variantKind === 'skip' ? [] : full.blocks.map((block) => ({ ...block })));
    changeSegment({ ...active, variants: [...active.variants, variant] });
    setVariantId(variant.id);
  }

  function earlierClaims(claim: Claim): Claim[] {
    if (!draft || !active) return [];
    const earlier = new Set(draft.segments.slice(0, active.order).flatMap((segment) => segment.claim_ids));
    const blocks = active.variants.find((variant) => variant.kind === 'full')?.blocks ?? [];
    for (const block of blocks) {
      if (block.claim_id === claim.id) break;
      if (block.claim_id) earlier.add(block.claim_id);
    }
    return draft.claims.filter((item) => earlier.has(item.id) || claim.requires.includes(item.id));
  }

  function removeSlide(slideId: string) {
    if (!draft) return;
    change({
      ...draft,
      slides: draft.slides.filter((slide) => slide.id !== slideId).map((slide, order) => ({ ...slide, order })),
      segments: draft.segments.map((segment) => ({ ...segment, slide_ids: segment.slide_ids.filter((key) => key !== slideId) })),
      claims: draft.claims.map((claim) => claim.evidence_ref === 'slide:' + slideId
        ? { ...claim, evidence_ref: null } : claim),
    });
  }

  return <main className="wb-root">
    <header className="wb-header">
      <div>
        <h1>{currentProject?.title ?? '演讲工作台'}</h1>
        {draft && <p>{savedId ? '版本 ' + draft.revision : '新草稿'} <span aria-hidden="true">·</span>
          {' '}{dirty ? '尚未保存' : frozen ? '已冻结' : draft.status === 'REVIEW' ? '审核中' : '草稿已保存'}
        </p>}
      </div>
      {draft && <div className="wb-actions">
        {!frozen ? <>
          <button type="button" className="wb-button wb-primary" onClick={saveDraft} disabled={savingState}>
            {pending ? '正在处理…' : '保存草稿'}
          </button>
          <button type="button" className="wb-button" disabled={!savedId || dirty || !fullReviewed || savingState}
            onClick={freeze}>冻结版本</button>
        </> : <>
          <Field label="会话模式">
            <select value={mode} disabled={savingState} onChange={(event) => setMode(event.target.value as Mode)}>
              <option value="REHEARSAL">排练</option><option value="LIVE">正式</option>
            </select>
          </Field>
          <button type="button" className="wb-button wb-primary" disabled={savingState}
            onClick={startRoom}>创建房间</button>
        </>}
      </div>}
    </header>

    {error && <p role="alert" className="wb-feedback wb-error">{error}</p>}
    {notice && <p role="status" className="wb-feedback">{notice}</p>}

    <section className="wb-project-controls" aria-label="项目">
      <form className="wb-project-form" onSubmit={event => createProject(event)}>
        <Field label="项目名称">
          <input required maxLength={200} value={projectTitle} placeholder="输入本次演讲的项目名称"
            onChange={(event) => setProjectTitle(event.target.value)} />
        </Field>
        <button type="submit" className="wb-button" disabled={pending || loading || !projectTitle.trim()}>创建项目</button>
      </form>
      <button type="button" className="wb-button wb-primary" disabled={savingState || loading}
        onClick={event => createProject(event, true)}>新建四人示例</button>
      {projects.length > 0 && <Field label="打开项目">
        <select value={project} onChange={(event) => chooseProject(event.target.value)} disabled={pending || loading}>
          <option value="">选择项目</option>
          {projects.map((item) => <option key={item.id} value={item.id}>{item.title}</option>)}
        </select>
      </Field>}
      {draft && <div className="wb-revisions">
        {plans.length > 0 && <Field label="讲稿版本">
          <select value={savedId ?? ''} disabled={savingState} onChange={(event) => {
            const next = plans.find((plan) => plan.id === event.target.value);
            if (next && (!dirty || window.confirm('放弃未保存的修改并切换版本？'))) {
              setError('');
              setNotice('');
              openPlan(next, true);
            }
          }}>
            {!savedId && <option value="">新草稿</option>}
            {plans.map((plan) => <option key={plan.id} value={plan.id}>
              版本 {plan.revision}{plan.status === 'FROZEN' ? ' · 已冻结' : ''}
            </option>)}
          </select>
        </Field>}
        {savedId && <button type="button" className="wb-button" disabled={savingState} onClick={() => {
          if (dirty && !window.confirm('放弃未保存的修改并创建新稿？')) return;
          const next = savedId && frozen ? { ...draft, id: id(), status: 'DRAFT' as const } : newPlan(project);
          setError('');
          setNotice('');
          openPlan(next, false);
        }}>{frozen ? '以此稿创建新版本' : '新建草稿'}</button>}
      </div>}
    </section>

    {(loading || loadingPlans) && <p className="wb-empty" role="status">正在加载项目和讲稿…</p>}
    {!draft && !loading && !loadingPlans && <section className="wb-empty">
      <h2>准备一场演讲</h2>
      <p>创建一个项目，然后录入成员、时间预算和分工讲稿。</p>
    </section>}
    {draft && active && selectedVariant && <div className="wb-grid">
      <aside className="wb-panel wb-setup" aria-label="计划与成员">
        <section>
          <h2>计划</h2>
          <fieldset className="wb-bare" disabled={!editable}>
            <Field label="讲稿语言">
              <select value={draft.language} onChange={(event) => change({ ...draft, language: event.target.value as Language })}>
                <option value="zh">中文</option><option value="en">英语</option>
                <option value="mixed">中英混合</option><option value="unknown">未指定</option>
              </select>
            </Field>
            <Field label="总时长（秒）">
              <input type="number" min={1} max={14400} step={0.001} value={seconds(draft.total_ms)}
                onChange={(event) => change({ ...draft, total_ms: milliseconds(event.target.valueAsNumber) })} />
            </Field>
          </fieldset>
          <p className={'wb-budget' + (allocated === draft.total_ms ? '' : ' wb-budget-open')}>
            已分配 {budgetText(allocated)} / {budgetText(draft.total_ms)}
          </p>
        </section>
        <section>
          <div className="wb-subhead"><h2>成员</h2>
            <button type="button" className="wb-text-button" disabled={!editable || draft.members.length >= 20}
              onClick={() => change({
                ...draft, members: [...draft.members, newMember(Math.max(0, draft.total_ms - allocated))],
              })}>添加成员</button>
          </div>
          <fieldset className="wb-bare" disabled={!editable}>
            {draft.members.map((member, index) => <MemberEditor key={member.id} member={member} index={index}
              removable={draft.members.length > 1 && !draft.segments.some((segment) => segment.speaker_id === member.id)}
              onChange={(next) => change({ ...draft, members: draft.members.map((item) => item.id === next.id ? next : item) })}
              onRemove={() => change({ ...draft, members: draft.members.filter((item) => item.id !== member.id) })}
            />)}
          </fieldset>
        </section>
        <section>
          <div className="wb-subhead"><h2>段落</h2>
            <button type="button" className="wb-text-button" disabled={!editable || draft.segments.length >= 200}
              onClick={addSegment}>添加段落</button>
          </div>
          <ol className="wb-segments">
            {draft.segments.map((segment) => {
              const speaker = draft.members.find((member) => member.id === segment.speaker_id);
              return <li key={segment.id}><button className="wb-segment" type="button"
                aria-current={segment === active ? 'true' : undefined} onClick={() => {
                  setSegmentId(segment.id);
                  setVariantId('');
                }}>
                <span>第 {segment.order + 1} 段</span><small>{speaker?.display_name || '未填写姓名'}</small>
              </button></li>;
            })}
          </ol>
        </section>
      </aside>

      <section className="wb-panel wb-editor" aria-label="讲稿编辑">
        <div className="wb-subhead wb-script-heading">
          <h2>第 {active.order + 1} 段讲稿</h2>
          <div className="wb-actions">
            <button type="button" className="wb-text-button" disabled={!editable || active.order === 0}
              onClick={() => moveSegment(-1)}>上移</button>
            <button type="button" className="wb-text-button" disabled={!editable || active.order === draft.segments.length - 1}
              onClick={() => moveSegment(1)}>下移</button>
            <button type="button" className="wb-text-button" disabled={!editable || draft.segments.length < 2}
              onClick={removeSegment}>移除此段</button>
          </div>
        </div>
        <fieldset className="wb-bare" disabled={!editable}>
          <Field label="此段发言人">
            <select value={active.speaker_id} onChange={(event) => changeSegment({ ...active, speaker_id: event.target.value })}>
              {draft.members.map((member, index) => <option key={member.id} value={member.id}>
                {member.display_name || '成员 ' + (index + 1)}
              </option>)}
            </select>
          </Field>
          {draft.slides.length > 0 && <fieldset className="wb-bare">
            <legend>关联公开页</legend>
            {draft.slides.map((slide) => <label className="wb-check" key={slide.id}>
              <input type="checkbox" checked={active.slide_ids.includes(slide.id)} onChange={(event) => changeSegment({
                ...active, slide_ids: event.target.checked ? [...active.slide_ids, slide.id]
                  : active.slide_ids.filter((key) => key !== slide.id),
              })} />{slide.order + 1} · {slide.public_title || '未命名'}
            </label>)}
          </fieldset>}
        </fieldset>
        <div className="wb-variants" aria-label="讲稿分支">
          {active.variants.map((variant, index) => <button type="button" key={variant.id}
            className="wb-variant" aria-pressed={variant === selectedVariant}
            onClick={() => setVariantId(variant.id)}>
            {variantNames[variant.kind]}{active.variants.filter((item) => item.kind === variant.kind).length > 1 ? ' ' + (index + 1) : ''}
          </button>)}
        </div>
        <fieldset className="wb-bare wb-script-blocks" disabled={!editable}>
          {selectedVariant.blocks.map((block, index) => <div className="wb-block" key={block.id}>
            <Field label={'讲稿文本 ' + (index + 1)}>
              <textarea aria-label={'讲稿文本 ' + (index + 1)} rows={index === 0 ? 7 : 4} maxLength={20000} value={block.text} placeholder="输入这段要讲的话"
                onChange={(event) => changeVariant({ ...selectedVariant, blocks: selectedVariant.blocks.map((item) =>
                  item.id === block.id ? { ...item, text: event.target.value } : item) })} />
            </Field>
            <div className="wb-block-meta">
              {selectedVariant.kind !== 'skip' && localClaims.length > 0 && <Field label="关联论点">
                <select value={block.claim_id ?? ''} onChange={(event) => changeVariant({
                  ...selectedVariant, blocks: selectedVariant.blocks.map((item) => item.id === block.id
                    ? { ...item, claim_id: event.target.value || null } : item),
                })}>
                  <option value="">无论点 · 过渡文本</option>
                  {localClaims.map((claim) => <option key={claim.id} value={claim.id}
                    disabled={selectedVariant.blocks.some((other) => other.id !== block.id && other.claim_id === claim.id)}>
                    {claim.text || '未填写论点'}
                  </option>)}
                </select>
              </Field>}
              <button type="button" className="wb-text-button" disabled={selectedVariant.kind === 'full' && selectedVariant.blocks.length < 2}
                aria-label={'移除讲稿文本 ' + (index + 1)} onClick={() => changeVariant({
                  ...selectedVariant, blocks: selectedVariant.blocks.filter((item) => item.id !== block.id),
                })}>移除文本块</button>
            </div>
          </div>)}
          <button type="button" className="wb-button"
            onClick={() => changeVariant({ ...selectedVariant, blocks: [...selectedVariant.blocks, newBlock()] })}>
            添加文本块
          </button>
        </fieldset>
        {editable && <div className="wb-script-actions">
          <Field label="新增分支类型">
            <select value={variantKind}
              onChange={(event) => setVariantKind(event.target.value as Exclude<Variant['kind'], 'full'>)}>
              <option value="short">精简稿</option><option value="minimal">极简稿</option><option value="skip">跳过</option>
            </select>
          </Field>
          <button type="button" className="wb-button" disabled={active.variants.length >= 8} onClick={addVariant}>
            新增分支
          </button>
          {selectedVariant.kind !== 'full' && <button type="button" className="wb-text-button" onClick={() => {
            if (!window.confirm('移除此讲稿分支？')) return;
            changeSegment({ ...active, variants: active.variants.filter((variant) => variant.id !== selectedVariant.id) });
            setVariantId('');
          }}>移除此分支</button>}
        </div>}
        {selectedVariant.kind !== 'full' && <details className="wb-compare">
          <summary>与完整稿对照</summary>
          <div>
            <section><h3>完整稿</h3>{active.variants.find(item => item.kind === 'full')?.blocks.map(block =>
              <p key={block.id}>{block.text}</p>)}</section>
            <section><h3>{variantNames[selectedVariant.kind]}</h3>{selectedVariant.blocks.map(block =>
              <p key={block.id}>{block.text}</p>)}
              {selectedVariant.blocks.length === 0 && <p>该分支不包含讲稿正文。</p>}</section>
          </div>
          {localClaims.filter(claim => !selectedVariant.blocks.some(block => block.claim_id === claim.id)).map(claim =>
            <p key={claim.id}>{claim.mandatory ? '缺少必讲 · ' : '省略可选 · '}{claim.text}</p>)}
        </details>}
      </section>

      <aside className="wb-panel wb-review" aria-label="论点与审核">
        <section>
          <h2>审核</h2>
          <p className="wb-muted">已审核完整稿 {draft.segments.filter((segment) => segment.variants.some(
            (variant) => variant.kind === 'full' && variant.status === 'APPROVED')).length} / {draft.segments.length}</p>
          {!frozen && <>
            <p className="wb-muted">{dirty || !savedId ? '保存讲稿后可审核。'
              : selectedVariant.status === 'APPROVED' ? '所选稿件已审核。' : '请核对所选稿件中的必讲论点和关键字词。'}</p>
            <button type="button" className="wb-button" disabled={savingState || dirty || !savedId
              || selectedVariant.status !== 'DRAFT'} onClick={reviewVariant}>确认审核</button>
          </>}
        </section>
        <section>
          <div className="wb-subhead"><h2>本段论点</h2>
            <button type="button" className="wb-text-button" disabled={!editable} onClick={addClaim}>添加论点</button>
          </div>
          {localClaims.length === 0 && <p className="wb-muted">此段暂无论点。</p>}
          <fieldset className="wb-bare" disabled={!editable}>
            {localClaims.map((claim, index) => <ClaimEditor key={claim.id} claim={claim} index={index}
              earlierClaims={earlierClaims(claim)} slides={draft.slides} onRemove={() => removeClaim(claim.id)}
              onChange={(next) => change({ ...draft, claims: draft.claims.map((item) => item.id === next.id ? next : item) })}
            />)}
          </fieldset>
        </section>
        <section>
          <div className="wb-subhead"><h2>公开页</h2>
            <button type="button" className="wb-text-button" disabled={!editable} onClick={() => change({
              ...draft, slides: [...draft.slides, { id: id(), order: draft.slides.length, public_title: '', asset_ref: null }],
            })}>添加页</button>
          </div>
          {draft.slides.length === 0 && <p className="wb-muted">可为投影添加公开标题。</p>}
          <fieldset className="wb-bare" disabled={!editable}>
            {draft.slides.map((slide) => <div className="wb-slide" key={slide.id}>
              <Field label={'公开页 ' + (slide.order + 1) + ' 标题'}>
                <input value={slide.public_title} maxLength={200} onChange={(event) => change({
                  ...draft, slides: draft.slides.map((item) => item.id === slide.id
                    ? { ...item, public_title: event.target.value } : item),
                })} />
              </Field>
              <button type="button" className="wb-text-button" onClick={() => removeSlide(slide.id)}
                aria-label={'移除公开页 ' + (slide.order + 1)}>移除</button>
            </div>)}
          </fieldset>
        </section>
      </aside>
    </div>}
  </main>;
}
