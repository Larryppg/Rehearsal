import { useEffect, useRef, useState } from 'react';
import { derive, duration, finish, type Frame, type Kind, locked, rate, record, scenarios, type Scene,
  slides, start, stepSeconds, target, tick, total } from './tour';
import { useNarration } from './useNarration';
import './roadshow.css';

const credit = 'Courtesy NASA/JPL-Caltech';


export function DemoEntry({ disabled = false }: { disabled?: boolean }) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [guided, setGuided] = useState(true);
  const [open, setOpen] = useState(false);

  return <>
    <button type="button" className="tour-entry" aria-label="一键体验演示" disabled={disabled}
      onClick={() => {
        setGuided(true);
        setOpen(true);
        dialog.current?.showModal();
      }}>
      <span className="tour-entry-copy">
        <span className="tour-entry-tag">星际旅行指南 · 60 秒互动演示</span>
        <strong>一键体验演示 <span aria-hidden="true">→</span></strong>
        <span>台上多讲了 40 秒。你愿意删掉下一段的例子吗？</span>
      </span>
      <span className="tour-entry-art" aria-hidden="true">
        <img alt="" src={slides[0].poster} />
        <small>{credit}</small>
      </span>
    </button>
    <button type="button" disabled={disabled} className="tour-free" onClick={() => {
      setGuided(false); setOpen(true); dialog.current?.showModal();
    }}>我来处理</button>
    <dialog className="tour-modal" ref={dialog} aria-label="星际旅行指南模拟演示" onClose={() => setOpen(false)}>
      {open && <Roadshow guided={guided} narrate onExit={() => dialog.current?.close()} />}
    </dialog>
  </>;
}

const pages = slides.map(({ name, poster, title, caption }) => ({ name, poster, title, caption }));
function Deck({ index }: { index: number }) {
  const slide = pages[index];
  return <section className={'tour-slide tour-planet-' + index} aria-label="模拟 PPT">
    <div className="tour-slide-copy">
      <span>星际旅行指南　/　0{index + 1}</span>
      <div>
        <b>{slide.name}</b>
        <h1>{slide.title}</h1>
        <p>{slide.caption}</p>
      </div>
      <small>{credit}</small>
    </div>
    {pages.map((page, i) => <img key={page.name} hidden={i !== index} src={page.poster}
      alt={page.name + ' 旅行海报'} />)}
  </section>;
}

function Response({ frame, line, recover }: { frame: Frame; line: string; recover: () => void }) {
  const { scenario, age, time } = frame;
  if (!scenario) return null;
  const speed = rate(scenario);
  const remaining = stepSeconds - time % stepSeconds;
  const pageSeconds = speed ? Math.ceil(remaining / speed) : Infinity;
  const recovery = Math.min(pageSeconds, Math.ceil((80 - age) / 10));
  const prompt = {
    '忘词': ['停顿中 · 已保留原句', '从这句接上，“' + line + '”', '接着讲'],
    '脱稿': [age < 25 ? '定位不确定 · 暂停跟稿' : '无法匹配原稿 · 已冻结高亮',
      '这段话不计入已讲内容。回到高亮句后再继续。', '回到原稿'],
    '语速太慢': ['语速降至 0.65 倍 · 有超时风险', '按当前速度，本页还需约 ' + pageSeconds + ' 秒。保留高亮句，缩短举例。', '恢复语速'],
    '语速太快': ['语速升至 1.5 倍 · 请放慢', '按当前速度，约 ' + pageSeconds + ' 秒就会翻页。请在句尾停一拍，让听众看图。', '恢复语速'],
  }[scenario];
  return <div className="tour-response">
    <b>{prompt[0]}</b>
    <p>{prompt[1]}</p>
    <button onClick={recover}>{prompt[2]}</button>
    <small>{recovery} 秒后自动恢复</small>
  </div>;
}

type Vote = (kind: Kind) => void;
const roles = ['全局总览','主持','台上','候场','幕后','观众','复盘'] as const;
type Role = typeof roles[number];

function Track({ label, amounts, scale }: { label: string; amounts: number[]; scale: number }) {
  return <div className="orbit-track"><small>{label}</small><div>
    {amounts.map((amount, i) => <span key={i} style={{width: 100 * amount / scale + '%'}}>
      {slides[i].speaker} <b>{duration(amount)}</b></span>)}
    <i style={{left: 100 * target / scale + '%'}} />
  </div></div>;
}

function Host({ s, vote }: { s: Scene; vote: Vote }) {
  const scale = Math.max(s.forecast, target);
  return <section className="orbit-host pane">
    <div className="eyebrow">主持台　/　团队时间轴 <span>截止 10:00</span></div>
    <div className="orbit-numbers"><div><small>预计总用时</small>
      <strong>{duration(s.forecast)}</strong></div>
      <div className={s.forecast > target ? 'warn' : 'good'}>{s.forecast > target ?
        '超时 +' + duration(s.forecast - target) : '预计按时'}<small>还需 {duration(s.forecast - s.elapsed)}</small></div>
      <div>第 {s.index + 1} 棒<small>{slides[s.index].speaker} 正在讲</small></div>
    </div>
    <Track label="现行" amounts={s.budgets} scale={scale}/>
    <Track label={s.pending ? '提议' : '原定'} amounts={s.pending ? s.proposed : slides.map(p => p.budget)} scale={scale}/>
    {s.pending && <div className="orbit-info">整段备选稿已审核 · 花园 −20 秒 / 舞池 −15 秒 / 河流 −5 秒<br/>
      必留「{locked}」→ 后文据此说明植物是否存在。</div>}
    <div className="orbit-status">{s.gap ? '无可行组合 · 全部可省 40 秒，仍差 ' + s.gap + ' 秒' :
      s.pending ? (s.host ? '主持、' : '') + '小林、小舟、小满' + (s.yes ? '、小夏' : '') + '已确认 · 仍用原稿' :
      s.outcome || (s.t < 6 ? '等待定稿 · 仅用匹配的定稿更新位置' : '临时多讲一个例子 · 下一棒顺延')}</div>
    {s.pending && <div className="orbit-buttons">
      <button onClick={() => vote(s.host ? '暂缓' : '主持批准')}>{s.host ? '暂缓批准' : '主持批准'}</button>
      <button onClick={() => vote('撤回')}>撤回提案</button>
    </div>}
  </section>;
}

function Speaker({ s, vote, frame }: { s: Scene; vote: Vote; frame: Frame }) {
  const person = slides[s.index];
  const spent = s.elapsed - s.used.slice(0,s.index).reduce((a,b) => a+b, 0);
  return <section className="pane orbit-speaker">
    <div className="eyebrow">{person.speaker} · 台上提词 <span>本人剩余 {duration(s.budgets[s.index] - spent)}</span></div>
    <strong>{s.lines[s.current]}</strong>
    <p>下一句　{s.lines[s.current + 1] ?? (slides[s.index+1] ? '请' + slides[s.index+1].speaker + '接棒' : '谢谢大家')}</p>
    {person.extra && !s.cuts[s.index] && <small>原稿保留 · {person.extra}</small>}
    {s.detour || frame.scenario === '脱稿' ? <b className="warn">定位冻结 · 从「{s.lines[s.current]}」接回</b> :
      <small>{frame.scenario === '忘词' ? '忘词提示' : '关键词'} · {['两道影子','画家的想象','流浪行星','地球绿洲'][s.index]}</small>}
    {s.index === 1 && s.skipped && <button onClick={() => vote('补讲')}>补讲并定稿</button>}
  </section>;
}

function Phone({ s, vote, frame }: { s: Scene; vote: Vote; frame: Frame }) {
  if (s.index === 1) return <Speaker s={s} vote={vote} frame={frame}/>;
  const next = slides[s.index + 1];
  const eta = Math.max(0, s.used.slice(0,s.index+1).reduce((a,b) => a+b,0) - s.elapsed);
  return <section className="orbit-phone pane">
    <div className="eyebrow">候场手机 <span>{s.online ? '● 已同步' : '○ 已断线'}</span></div>
    {next ? <>
      <h2>{next.speaker} · 第 {s.index+2} 棒</h2>
      <small>{s.t >= 22 && s.t < 24 ? '交接候选 · 等待开口确认' : s.step === 1 ? '即将登场 · 等待交接' :
        '预计 ' + duration(eta) + ' 后登场'}</small>
      {s.index === 0 && s.t < 12 && <small>登场时刻 {s.used[0] !== 150 && '02:30 → '}{duration(s.used[0])}</small>}
      {s.pending ? <div className="tour-decision">
        <div className="orbit-delta">02:30 → {duration(s.proposed[1])}</div>
        <small>建议省去 · 20 秒</small><p><del>{slides[1].extra}</del></p>
        <small>锁定 · 下一句依赖</small><p className="good">{locked}</p>
        <p>这里真的有植物吗？我们还不知道。</p>
        <b>{3 + Number(s.host) + Number(s.yes)} / 5 已确认 · 原稿有效</b>
        <small>{s.auto && !s.yes && s.t < 21 ? '导览将模拟小夏同意' : '还剩 ' + Math.ceil(24 - s.t) + ' 秒'}</small>
        <div className="orbit-buttons">
          <button disabled={!s.online || s.yes} className="tour-primary" onClick={() => vote('同意')}>{s.yes ? '等待主持' : '模拟同意'}</button>
          <button disabled={!s.online} onClick={() => vote('拒绝')}>保留原稿</button>
        </div>
      </div> : <>
        <div className="orbit-delta">{duration(s.budgets[s.index+1])} <small>本人预算</small></div>
        <small>{s.applied ? '精简稿' : '原稿'} · 开场句</small><p>{next.lines[0]}</p>
        {!s.cuts[s.index+1] && <p>{next.extra}</p>}
        <b>{s.gap ? '无可行组合 · 仍差 ' + s.gap + ' 秒' : s.outcome || '准备接棒'}</b>
      </>}
    </> : <><h2>最后一棒</h2><p>所有成员已登场</p></>}
  </section>;
}

function Backstage({ s, frame }: { s: Scene; frame: Frame }) {
  const frozen = s.detour || frame.scenario === '脱稿' || frame.scenario === '忘词';
  return <section className="pane orbit-back">
    <div className="eyebrow">幕后　/　场控概念预览 <span>只读</span></div>
    <h2 className={frozen ? 'warn' : 'good'}>{frozen ? '定位异常 · 光标冻结' : '系统运行中'}</h2>
    <p>模拟声音输入 · {frame.scenario === '忘词' ? '静音' : '有信号'}　/　候场端{s.online ? '在线' : '断线'}</p>
    <p>公开页 0{s.index+1}　/　{s.t >= 22 && s.t < 24 ? '交接候选' : '第 ' + (s.index+1) + ' 棒'}</p>
    <hr/>
    {s.events.filter(e => /定位|匹配|脱稿|接棒|交接|断线|重连|开场|开口|忘词|恢复/.test(e.title)).slice(-5).map((e,i) =>
      <p key={i}><time>{duration(e.at)}</time>　{e.title}</p>)}
  </section>;
}

function Recap({ s, replay, retry, previous }: { s: Scene; replay: () => void; retry: () => void; previous: string[] }) {
  const [evidence, setEvidence] = useState<number>();
  const log = useRef<HTMLDivElement>(null);
  const selected = evidence === undefined ? undefined : s.events[evidence];
  function inspect(index: number) {
    setEvidence(index);
    log.current?.scrollTo(0, 0);
    log.current?.scrollIntoView({ block: 'nearest' });
  }
  return <section className="tour-recap">
    <div className="pane">
      <div className="eyebrow">演示复盘　/　{s.t === total ? '本轮结束' : '截至当前'} <span>{s.outcome || '尚未调整'}</span></div>
      <div className="orbit-numbers"><div><small>原计划</small>10:00</div>
        <div><small>{s.before === undefined ? '当前预计' : '调整前预计'}</small>{duration(s.before ?? s.forecast)}</div>
        <div><small>模拟实际用时</small><strong data-actual="">{duration(s.elapsed)}</strong></div></div>
      {slides.map((p,i) => <div className="orbit-result" key={i}><b>{p.speaker}</b>
        <span>{duration(p.budget)} → {duration(Math.max(0, Math.min(s.used[i], s.elapsed - s.used.slice(0,i).reduce((a,b)=>a+b,0))))}</span>
        <span>{s.cuts[i] ? '删去 · '+p.extra : '保持原稿'}</span></div>)}
      <p>「{locked}」<br/>{s.applied ? '保留在精简稿' : '保留在原稿'}　/　{s.covered ? '已讲出' : '待核对'}</p>
      <p className="good">下轮建议 · {s.skipped ? '优先补讲画家的想象，再解释植物。' : s.forecast > target ? '缩短开场的影子案例，留足交接时间。' :
        s.events.some(e=>e.title.includes('脱稿')) ? '用“流浪行星”作恢复锚点。' : '继续核对下一次交接。'}</p>
      {previous.map((row,i) => <p key={i}><small>{i === previous.length-1 ? '上轮' : '第 ' + (i+1) + ' 轮'} · {row}</small></p>)}
      <div className="orbit-buttons"><button onClick={retry}>回到决策点</button>
      <button className="tour-primary" onClick={replay}>再演一次</button></div>
    </div>
    <div ref={log} className="pane orbit-log">
      <div className="eyebrow">事件证据 · 节选时间</div>
      {s.events.some(e => e.script) && <button onClick={() => inspect(s.events.findIndex(e => e.script))}>查看发言证据</button>}
      {selected?.script && <p className="orbit-proof">原稿 · {selected.script}<br/>模拟发言 · {selected.speech ?? '无定稿'}</p>}
      {s.events.slice().reverse().map((e,i) => e.script ?
        <button key={i} onClick={() => inspect(s.events.length - 1 - i)}>{duration(e.at)}　{e.title} ↗</button> :
        <p key={i}><time>{duration(e.at)}</time>　{e.title}</p>)}
    </div>
  </section>;
}

export function Roadshow({ onExit, narrate = false, guided = true }: {
  onExit: () => void; narrate?: boolean; guided?: boolean;
}) {
  const [frame, setFrame] = useState(() => start(guided));
  const [playing, setPlaying] = useState(guided);
  const [scrubbing, setScrubbing] = useState(false);
  const [projected, setProjected] = useState<number | null>(null);
  const [focus, setFocus] = useState<Role | null>(guided ? null : '全局总览');
  const [previous, setPrevious] = useState<string[]>([]);
  const [more, setMore] = useState(false);
  const { time, scenario } = frame;
  const s = derive(frame);
  const { step, index } = s;
  const done = step === finish;
  const presenting = projected !== null;
  const running = playing && !done && !scrubbing && !presenting;
  const role = done ? '复盘' : focus ?? (time >= 16 && time < 21 ? '候场' :
    time >= 38 && time < 44 ? '幕后' : time >= 51 ? '观众' : '全局总览');
  const narration = useNarration(running && role !== '观众' && role !== '幕后' ? s.spoken : '', index,
    scenario === '脱稿' ? 1 : rate(scenario) * s.lines.length / 3, narrate,
    scenario === '脱稿' ? frame.age / 40 : s.fraction);
  useEffect(() => {
    if (!running) return;
    const timer = window.setInterval(() => setFrame(tick), 100);
    return () => window.clearInterval(timer);
  }, [running]);

  function seek(seconds: number) {
    setMore(false);
    setFrame(prev => ({ ...(prev.scenario ? record(prev, '恢复') : prev), time: seconds, scenario: undefined, age: 0 }));
  }
  function reset() {
    setFrame(start(true)); setPlaying(true); setFocus(null); setProjected(null); setPrevious([]); setMore(false);
  }
  function jump(target: number, play = false) {
    setPlaying(play); setProjected(null);
    if (!target) { setFrame({ ...start(guided), time: 0 }); setFocus(guided ? null : '全局总览'); setMore(false); }
    else seek(target * stepSeconds);
  }
  function retry(play = false) {
    if (done) setPrevious(history => [...history, [s.outcome, duration(s.elapsed),
      ...s.events.filter(e => /加词|忘词|断线|跳过|暂缓|语速/.test(e.title)).map(e => e.title)].join(' · ')]);
    setMore(false);
    setFrame({ ...start(false), actions: play ? [] : frame.actions.filter(a => a.at < 12 && a.kind !== '导览') });
    setPlaying(play); setFocus('全局总览');
  }
  function manual(f: Frame) { return derive(f).auto ? record(f, '自由') : f; }
  function vote(kind: Kind) {
    setMore(false);
    let next = record(manual(frame), kind);
    if (kind === '同意' || kind === '拒绝') {
      if (derive(next).outcome && guided && focus === null) next = { ...next, time: 24 };
    }
    setFrame(next);
    if (kind === '拒绝' || kind === '同意') setFocus('全局总览');
  }
  function switchRole(r: Role) {
    setMore(false);
    setFocus(r);
    if (time < 21) setFrame(manual(frame));
  }
  function move(direction: number) {
    if (presenting) setProjected(Math.max(0, Math.min(projected + direction, slides.length - 1)));
    else jump(Math.max(0, Math.min(step + direction, finish)));
  }
  useEffect(() => {
    function key(event: KeyboardEvent) {
      if (event.altKey || event.ctrlKey || event.metaKey) return;
      if (event.target instanceof HTMLInputElement && event.key !== 'Escape' && event.key !== ' ') return;
      switch (event.key) {
        case 'ArrowLeft': move(-1); break;
        case 'ArrowRight': move(1); break;
        case 'Home': presenting ? setProjected(0) : jump(0); break;
        case 'Escape': onExit(); break;
        case ' ':
          if (presenting || done || event.target instanceof HTMLButtonElement) return;
          setPlaying(value => !value);
          break;
        default: return;
      }
      event.preventDefault();
    }
    window.addEventListener('keydown', key);
    return () => window.removeEventListener('keydown', key);
  });


  const overview = role === '全局总览';
  const publicOnly = presenting || role === '观众';
  const status = s.applied ? '5 / 5 已确认 · 精简稿' : s.outcome ? s.outcome + ' · 保留原稿' :
    s.pending ? (3 + Number(s.host) + Number(s.yes)) + ' / 5 已确认 · 原稿有效' : '原稿';
  const live = <div className="tour-live"><small>{s.partial ? '临时识别 · 光标不动' : '模拟发言'}</small>
    <span>{s.spoken ? <>{s.spoken.slice(0, Math.ceil(s.spoken.length * s.fraction) + 1)}
      <span>{s.spoken.slice(Math.ceil(s.spoken.length * s.fraction) + 1)}</span></>
      : '…… 停顿 ' + Math.floor(frame.age / 10) + ' 秒'}</span></div>;
  const props = { s, frame, vote };
  return <div className="tour-shell" data-speaker={slides[index].speaker} data-version={s.applied ? '精简稿' : '原稿'}>
    <header className="tour-header">
      <strong>Rehearsal <i>／</i> 星际旅行指南</strong>
      <span className="tour-badge">SIMULATION · 节选</span>
      {!done && !presenting && narration.available &&
        <button onClick={narration.toggle}>{narration.enabled ? '关闭旁白' : '开启旁白'}</button>}
      {!done && <button onClick={() => {
        setPlaying(false); setProjected(presenting ? null : index);
      }}>{presenting ? '返回讲稿' : '只看 PPT'}</button>}
      {presenting && <button onClick={() => document.fullscreenElement ? document.exitFullscreen() :
        document.querySelector('.tour-shell')?.requestFullscreen?.().catch(() => {})}>全屏</button>}
      <button onClick={onExit}>退出演示</button>
    </header>
    {!presenting && <nav className="orbit-nav">
      {roles.map(r => <button key={r} aria-pressed={role === r} disabled={done && r !== '复盘'}
        onClick={() => switchRole(r)}>{r}</button>)}
      {!done && <button className="tour-primary" onClick={() => {
        if (focus) { setFocus(null); setFrame(record(frame,'导览')); setPlaying(true); }
        else { setFocus(role); setFrame(manual(frame)); }
      }}>{focus ? '恢复导览' : '我来处理'}</button>}
    </nav>}
    {!presenting && !publicOnly && !done && <div className="orbit-strip">
      <b>{step === 1 ? '决策定格' : '排练'} {duration(s.elapsed)}</b>
      <span>{role === '幕后' ? '第 ' + (index+1) + ' 棒' : slides[index].speaker + ' · ' + status}</span>
      <small>{s.t >= 22 && s.t < 24 ? '交接候选 · 尚未换人' : s.events.at(-1)?.title}</small>
    </div>}
    <main key={role + (presenting ? '-ppt' : '')} className={'tour-stage ' + (publicOnly ? 'orbit-public' : overview ? 'orbit-overview' : 'orbit-focus')}>
      {role === '复盘' && !presenting ? <Recap s={s} previous={previous} replay={reset} retry={() => retry()}/> :
        publicOnly ? <Deck index={projected ?? index}/> : <>
          <div className="orbit-left">
            {(overview || role === '主持') && <Host s={s} vote={vote}/>}
            {role === '台上' && <Speaker {...props}/>}
            {role === '候场' && <Phone {...props}/>}
            {role === '幕后' && <Backstage s={s} frame={frame}/>}
            {overview && <section className="pane orbit-script">
              <div className="eyebrow">台上　/　跟稿节选 <span>{s.detour || scenario === '脱稿' || scenario === '忘词' ? '位置冻结' : s.partial ? '等待定稿' : '模拟跟稿'}</span></div>
              <div><small>{s.cuts[index] ? '精简稿' : '原稿'} · {slides[index].speaker}</small><mark>{s.lines[s.current]}</mark></div>
              {live}
              <div className="tour-note">{s.detour ? '脱稿 · 从“流浪行星”接回' :
                s.t >= 22 && s.t < 24 ? '听到交接词 · 等待小夏开口' :
                s.pending ? '只有主持和受影响的成员全部确认，才能同步换稿。' :
                s.t < 6 ? '观察小林如何用“两个太阳”改述“两颗恒星”。' : s.t < 12 ?
                '多讲影子的例子，小夏的登场时刻跟着推迟。' : status}</div>
            </section>}
            {role === '台上' && live}
          </div>
          <aside className="orbit-side">
            <div className="orbit-preview"><Deck index={index}/><small>观众投影 · 公开页</small></div>
            {!overview && role !== '幕后' && <small>整段估时 · 演示只播放节选</small>}
          </aside>
          {overview && <Phone {...props}/>}
        </>}
    </main>
    {!done && !publicOnly && <div className="orbit-tools">
      {scenario && (overview || role === '台上') && <Response frame={frame} line={s.lines[s.current]} recover={() => {
        setFrame({ ...record(frame,'恢复'), scenario: undefined, age: 0 }); setPlaying(true);
      }}/>}
      <div className="tour-scenarios" role="group" aria-label="模拟突发状况">
        <strong>模拟干预</strong>
        {scenarios.map(kind => <button key={kind} aria-pressed={scenario === kind} onClick={() => {
          setPlaying(true); setFocus('全局总览'); setMore(false);
          setFrame({ ...record(manual(frame),kind), age: 0, scenario: kind });
        }}>{kind}</button>)}
        <button onClick={() => retry(true)}>开场超时</button>
        <button onClick={() => setMore(!more)} aria-expanded={more}>更多情景</button>
        {more && <div className="orbit-more pane">
          <button onClick={() => vote('加词')} disabled={step === 1 && !!s.outcome}>加词</button><small>整段多用 10 秒</small>
          <button onClick={() => vote('跳段')} disabled={index !== 1 || time >= 27 || s.skipped}>跳段</button>
          <small>24–27 秒跳过小夏的必讲句</small>
          <button onClick={() => vote(s.online ? '断线' : '重连')}>{s.online ? '断线' : '重连'}</button>
          <small>{s.online ? '候场端暂时不能投票' : '同步本轮最新状态'}</small>
        </div>}
      </div>
    </div>}
    <footer className="tour-footer">
      <div className="tour-progress">
        <b>{presenting ? 'PPT ' + (projected + 1) + ' / ' + slides.length :
          done ? '演示结束' : step === 1 ? '团队确认' : '第 ' + (index + 1) + ' / 4 页'}</b>
        {!presenting && <>
          <input type="range" aria-label="演讲进度" min="0" max={total} step="0.1"
            value={time} aria-valuetext={duration(Math.floor(time))}
            style={{ backgroundSize: (100 * time / total) + '% 5px' }}
            onPointerDown={event => {
              event.currentTarget.setPointerCapture(event.pointerId);
              setScrubbing(true);
            }}
            onPointerUp={() => setScrubbing(false)}
            onPointerCancel={() => setScrubbing(false)}
            onLostPointerCapture={() => setScrubbing(false)}
            onBlur={() => setScrubbing(false)}
            onChange={event => seek(event.currentTarget.valueAsNumber)} />
          <span>演示 {duration(Math.floor(time))} / {duration(total)}</span>
        </>}
      </div>
      <div className="tour-controls">
        <button disabled={presenting ? projected === 0 : step === 0} onClick={() => move(-1)}>
          {presenting ? '上一页' : '上一步'}
        </button>
        {!presenting && !done && <button className="tour-primary" onClick={() => setPlaying(!playing)}>
          {playing ? '暂停' : '继续'}
        </button>}
        {!done && (presenting || step !== 1) && <button disabled={presenting && projected === slides.length - 1} onClick={() => move(1)}>
          {presenting ? '下一页' : step === 4 ? '看复盘' : '下一步'}
        </button>}
        {!presenting && !done && <button onClick={() => reset()}>重播</button>}
      </div>
    </footer>
  </div>;
}
