import kepler16b from './posters/Kepler16b.width-640.jpg';
import kepler186f from './posters/Kepler186f.width-640.jpg';
import pso from './posters/PSOj318.width-640.jpg';
import earth from './posters/earth.width-640.jpg';

// Localized excerpts for a simulated team talk. See README.md for source tours and image credits.
export const slides = [
  {
    name: 'Kepler-16b', poster: kepler16b, title: '一个人，\n两道影子', caption: '一颗绕着两颗恒星运行的行星',
    speaker: '小林', budget: 150, save: 0,
    lines: ['一个人，为什么有两道影子？',
      '抬头看，它绕着两颗恒星运行。',
      '换个太阳，草地还会是绿色吗？'],
    extra: '',
  },
  {
    name: 'Kepler-186f', poster: kepler186f, title: '草地会是\n红色的吗？', caption: '一幅关于红矮星的想象画',
    speaker: '小夏', budget: 150, save: 20,
    lines: ['红色草地是画家的想象。',
      '这里真的有植物吗？我们还不知道。',
      '这颗红矮星比太阳更冷、更红。'],
    extra: '白色的栅栏围着花园。',
  },
  {
    name: 'PSO J318.5-22', poster: pso, title: '等不到的\n日出', caption: '一颗独自在星际漂流的行星',
    speaker: '小舟', budget: 180, save: 15,
    lines: ['第三站是一颗流浪行星。',
      '它没有围绕一颗恒星运行。',
      '在这里，你等不到熟悉的日出。'],
    extra: '远处的舞池还亮着灯。',
  },
  {
    name: 'Earth', poster: earth, title: '最后一站，\n回到地球', caption: '我们已经拥有的星际绿洲',
    speaker: '小满', budget: 120, save: 5,
    lines: ['最后一站，我们回到了地球。',
      '旅行者终于可以摘下头盔了。',
      '原来，我们就住在一片绿洲里。'],
    extra: '山脚下还有一条河。',
  },
];

export const overrun = 40;
export const stepSeconds = 12;
export const finish = slides.length + 1; // One decision after the first slide, then the recap.
export const total = finish * stepSeconds;
export const scenarios = ['忘词', '语速太慢', '语速太快', '脱稿'] as const;
export type Scenario = typeof scenarios[number];

export const target = slides.reduce((n, s) => n + s.budget, 0);
export const locked = slides[1].lines[0];
export type Kind = Scenario | '恢复' | '加词' | '跳段' | '补讲' | '断线' | '重连' |
  '同意' | '拒绝' | '撤回' | '主持批准' | '暂缓' | '自由' | '导览' | '耗时';
type Action = { at: number; kind: Kind; cost?: number };
export type Frame = { time: number; scenario?: Scenario; age: number; actions: Action[]; auto: boolean };
export const start = (auto: boolean): Frame => ({ time: auto ? 0 : 12, age: 0, actions: [], auto });
export function duration(seconds: number) {
  const n = Math.max(0, Math.round(seconds));
  return [Math.floor(n / 60), n % 60].map(value => String(value).padStart(2, '0')).join(':');
}
export function rate(scenario?: Scenario) {
  return scenario === '语速太慢' ? .65 : scenario === '语速太快' ? 1.5 : scenario ? 0 : 1;
}

export function record(frame: Frame, kind: Kind): Frame {
  // Camera changes must not erase a recorded choice later on the timeline.
  const actions = frame.actions.filter(a => a.at <= frame.time || kind === '自由' || kind === '导览');
  actions.push({ at: frame.time, kind });
  return { ...frame, actions };
}

export function tick(frame: Frame): Frame {
  const { time, scenario, age } = frame;
  const progress = rate(scenario) / 10;
  const next = Math.min(total, Math.round((time + progress) * 1000) / 1000);
  if (!scenario) return { ...frame, time: next };
  // Count the actual extra wall time, even when the excerpt cursor is frozen.
  const actions = [...frame.actions, { at: time, kind: '耗时' as const, cost: .1 - progress }];
  if (age >= 79 || Math.floor(next / 12) !== Math.floor(time / 12)) {
    actions.push({ at: next, kind: '恢复' });
    return { ...frame, time: next, scenario: undefined, actions, age: 0 };
  }
  return { ...frame, time: next, actions, age: age + 1 };
}

const options = slides.map((s, index) => ({
  index, save: s.save, reviewed: true, kept: s.lines, required: index === 1 ? [locked] : [s.lines[0]],
}));
function solve(need: number) {
  // Approved edits omit only the optional example. The qualifier precedes the plant explanation.
  const available = options.filter(o => o.index > 0 && o.reviewed &&
    o.required.every(line => o.kept.includes(line)) &&
    (o.index !== 1 || o.kept.indexOf(locked) < o.kept.indexOf(slides[1].lines[1])));
  const combinations = available.reduce((all, o) => [...all, ...all.map(group => [...group, o])],
    [[]] as (typeof available)[]);
  const sum = (group: typeof available) => group.reduce((n, o) => n + o.save, 0);
  const best = combinations.sort((a, b) => sum(a) - sum(b)).find(g => sum(g) >= need - .001);
  return { cuts: slides.map((_, i) => best?.find(o => o.index === i)?.save ?? 0),
    gap: best ? 0 : Math.ceil(need - sum(available) - .001) };
}

type Evidence = { at: number; title: string; script?: string; speech?: string };
export function derive(frame: Frame) {
  const t = frame.time;
  const step = Math.floor(t / stepSeconds);
  const index = Math.min(3, Math.max(0, step - 1));
  const events: Evidence[] = [];
  function note(at: number, title: string, script?: string, speech?: string) {
    if (at <= t) events.push({ at, title, script, speech });
  }
  const extra = [0, 0, 0, 0];
  let online = true, host = true, yes = false, auto = frame.auto, skipped = false;
  let outcome = '';
  let skipAt = 0;
  let before: number | undefined;
  const pressure = (at: number) => at < 6 ? 0 : Math.min(overrun, (at - 6) * 10);
  const plan = () => solve(overrun + extra[0]);
  let cuts = [0, 0, 0, 0];
  function approve(at: number) {
    if (!online || !host || !yes || at >= 24 || outcome || plan().gap) return;
    cuts = plan().cuts;
    outcome = '已同步';
    note(at, '5 / 5 · 全员确认，预算与稿件同步');
  }
  note(0, '小林开场 · 公开第 1 页');
  note(2, '临时识别 · 光标保持');
  note(4, '定稿匹配 · 两颗恒星', slides[0].lines[1], '这颗星球有两个太阳。');
  note(6, '临时加讲 · 两道影子的例子');
  note(10, '开场增加 40 秒');
  const actions = frame.actions.filter(a => a.at <= t);
  // A replay folds the same inputs; guide choices are virtual events at fixed boundaries.
  type ReplayAction = { at: number; kind: Kind | '自动' | '到期' | '提案'; cost?: number };
  const timeline: ReplayAction[] = [{ at: 12, kind: '提案' },
    { at: 21, kind: '自动' }, { at: 24, kind: '到期' }, ...actions];
  for (const { at, kind, cost } of timeline.sort((a, b) => a.at - b.at)) {
    if (at > t) break;
    const who = Math.min(3, Math.max(0, Math.floor(at / 12) - 1));
    if (kind === '提案') {
      before = target + overrun + extra[0];
      note(at, plan().gap ? '压缩不足 · 保留原稿' : '主持、小林、小舟、小满确认 · 等待小夏');
    } else if (kind === '到期') {
      if (!outcome && !plan().gap) { outcome = '已过期'; note(at, '已过期 · 保留原稿'); }
    } else if (kind === '自由' || kind === '导览') {
      auto = kind === '导览';
    } else if (kind === '耗时') {
      extra[who] += cost ?? 0;
    } else if (kind === '加词') {
      extra[who] += 10;
      note(at, slides[who].speaker + ' 加词 · +10 秒');
      if (who === 0 && at >= 12 && !outcome && plan().gap)
        note(at, '重新核算 · 仍差 ' + plan().gap + ' 秒，提案失效');
    } else if (kind === '断线' || kind === '重连') {
      online = kind === '重连';
      note(at, online ? '候场端重连 · 已同步快照' : '候场端断线');
      if (online) approve(at);
    } else if (kind === '跳段' || kind === '补讲') {
      if (at < 24 || at >= 36 || (kind === '跳段' ? at >= 27 || skipped : !skipped)) continue;
      skipped = kind === '跳段';
      if (skipped) skipAt = at;
      note(at, skipped ? '跳过必讲句 · 待核对' : '补讲定稿 · 已核对', locked, skipped ? undefined : locked);
    } else if (['同意','拒绝','撤回','暂缓','主持批准','自动'].includes(kind)) {
      if (outcome || at < 12 || at >= 24 || plan().gap) continue;
      if (kind === '撤回' || (kind === '拒绝' && online)) {
        outcome = kind === '撤回' ? '已撤回' : '已拒绝';
        note(at, (kind === '撤回' ? '主持撤回' : '小夏拒绝') + ' · 保留原稿');
      } else if (kind === '暂缓' || kind === '主持批准') {
        host = kind === '主持批准';
        note(at, host ? '主持批准' : '主持暂缓批准');
      } else if (online && !yes && (kind === '同意' || auto)) {
        yes = true;
        note(at, '小夏同意' + (kind === '自动' ? ' · 导览模拟' : ''));
      }
      approve(at);
    } else note(at, slides[who].speaker + ' · ' + kind);
  }
  const proposed = plan();
  const applied = outcome === '已同步';
  const gap = !applied && t >= 12 && !outcome ? proposed.gap : 0;
  const pending = step === 1 && !outcome && !gap;
  const budget = (changes: number[]) => slides.map((s, i) =>
    i ? s.budget - changes[i] : s.budget + changes.reduce((a, b) => a + b, 0));
  const budgets = budget(cuts);
  const used = slides.map((s, i) => s.budget - cuts[i] + extra[i] + (i ? 0 : pressure(t))
    - (skipped && i === 1 ? 5 : 0));
  const speed = rate(frame.scenario);
  const remainingClip = Math.min(8 - frame.age / 10, (12 - t % 12) / (speed || 1));
  const forecast = used.reduce((a, b) => a + b, 0) + (speed ? remainingClip * (1-speed) : 0);
  const detour = t >= 39 && t < 41;
  const offset = index === 2 ? (t < 39 ? t - 36 : t < 41 ? 3 : 3 + (t - 41) * 9 / 7) : t % 12;
  const elapsed = used.reduce((sum, _, i) => {
    const progress = Math.max(0, Math.min(1, (t - [0,24,36,48][i]) / 12));
    // Two seconds of the third speaker's normal allowance are spent off script.
    if (i === 2 && index === 2)
      return sum + (budgets[i] - 2) * offset / 12 + Math.max(0, Math.min(2,t - 39)) + extra[i];
    // Skipping a line only shortens the remaining delivery, never time already spent.
    const omitted = skipped && i === 1 ? 5 * Math.min(1, (t - skipAt) / (36 - skipAt)) : 0;
    return sum + (slides[i].budget - cuts[i]) * progress + extra[i] + (i ? 0 : pressure(t)) - omitted;
  }, 0);
  note(22, '「下面请小夏」· 仅交接候选');
  note(24, '小夏开口确认 · 小林已讲，公开第 2 页');
  if (!skipAt) note(27, '小夏定稿 · 限定语已讲出', locked, locked);
  note(36, '小舟接棒 · 公开第 3 页');
  note(39, '脱稿 · 定位冻结，计时继续');
  note(41, '重新匹配 · 已恢复定位');
  note(48, '小满接棒 · 公开第 4 页');
  note(60, '结论完成 · ' + duration(elapsed));
  const lines = [...slides[index].lines];
  if (index && !cuts[index]) lines.splice(index === 1 ? 2 : 1, 0, slides[index].extra);
  if (skipped && index === 1) lines.shift();
  const position = step === 1 ? 2 : offset * lines.length / 12;
  const current = Math.min(lines.length - 1, Math.floor(position));
  const partial = t >= 2 && t < 4;
  const spoken = frame.scenario === '忘词' ? '' : frame.scenario === '脱稿' ? '说到旅行，我今天差点没赶上地铁。' :
    detour ? '说起旅行，先聊聊我的行李箱……' : step === 1 ? (t >= 22 ? '下面请小夏。' : '换个太阳，草地还会是绿色吗？') :
    partial || (t >= 4 && t < 6) ? '这颗星球有两个太阳。' :
    t >= 6 && t < 10 ? '两个太阳照过来，脚下就有两道影子。' : lines[current];
  return { t, step, index, lines, current, spoken, partial, detour, fraction: position - Math.floor(position),
    applied, before, pending, outcome: gap ? '无可行组合' : outcome, gap, cuts, proposed: budget(proposed.cuts),
    budgets, elapsed, forecast, used, online, host, yes, auto, skipped,
    covered: events.some(e => e.script === locked && e.speech === locked),
    events: events.sort((a, b) => a.at - b.at) };
}
export type Scene = ReturnType<typeof derive>;
