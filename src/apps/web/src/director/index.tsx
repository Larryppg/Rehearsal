import { useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { DeviceAudio } from '../base/DeviceAudio';
import { example, parts } from '../base/pitchText';
import { formatClock } from '../base/api';
import './screen.css';

declare const __PITCH_COUNTS__: number[];
const [server,web,unit,integration,e2e,core,plugins] = __PITCH_COUNTS__;
const seats = ['全场','主持','A · 开场','B · 讲者','C · 收尾','投影','复盘'];
const names = seats.slice(2,5);
const clock = (ms:number) => formatClock(Math.max(0,ms));
type Vote = {deadline:number; host:boolean; member:boolean};
type Log = {time:number; who:string; text:string};

function Director() {
  const [view, look] = useState(0);
  const [phase, setPhase] = useState<'ready'|'live'|'pause'|'end'>('ready');
  const [active, setActive] = useState(0);
  const [slide, show] = useState(0);
  const [started, mark] = useState([false,false,false]);
  const [short, shorten] = useState(false);
  const [vote, setVote] = useState<Vote>();
  const [result, setResult] = useState('');
  const [entries, log] = useState<Log[]>([]);
  const [used, setUsed] = useState([0,0,0]);
  const [anchor, setAnchor] = useState(0);
  const [now, tick] = useState(0);
  const live = phase === 'live';
  const ended = phase === 'end';
  const ready = phase === 'ready';
  const budget = [35000,short?40000:55000,30000];
  const base = used.reduce((a,b)=>a+b,0);
  const elapsed = base + (live ? Math.max(0,now-anchor) : 0);
  const left = vote ? Math.max(0,Math.ceil((vote.deadline-now)/1000)) : 0;
  const member = view >= 2 && view <= 4 ? view-2 : active;
  function event(who:string,text:string) {
    const time = base + (live ? performance.now()-anchor : 0);
    log(old => [...old,{time,who,text}]);
  }
  function cancel(reason:string, who='系统') {
    setResult(reason); setVote(undefined); event(who,reason);
  }
  useEffect(() => {
    if (!live) return;
    const id = setInterval(()=>tick(performance.now()),150);
    return ()=>clearInterval(id);
  },[live]);
  useEffect(() => {
    if (vote && now >= vote.deadline) cancel('确认超时，保留原稿');
  },[now,vote]);
  function begin() {
    const at = performance.now();
    setAnchor(at); tick(at); setPhase('live');
    mark(old => old.map((v,i)=>v || i===active));
    event('主持',ready?'开始路演':'继续路演');
  }
  function settle() {
    const at = performance.now();
    if (live) setUsed(old => old.map((v,i) => i===active?v+at-anchor:v));
    setAnchor(at); tick(at);
    if (vote) cancel('现场状态已变，保留原稿');
  }
  function switchTo(i:number) {
    if (i===active || ended) return;
    settle(); setActive(i);
    if (!ready) mark(old => old.map((v,k)=>v || i===k));
    event('总控',(ready?'指定开场为':'交给')+names[i]);
  }
  function propose() {
    const at = performance.now(); tick(at);
    setVote({deadline:at+15000,host:false,member:false}); setResult('');
    event('主持','提议删去倒计时的例子，预留 15 秒');
  }
  function decide(by:'host'|'member',accept=true) {
    if (!vote || vote[by]) return;
    if (performance.now() >= vote.deadline) return cancel('确认超时，保留原稿');
    const who = by==='host'?'主持':'B · 讲者';
    if (!accept) return cancel('已拒绝，保留原稿',who);
    const next = {...vote,[by]:true};
    if (next.host && next.member) {
      shorten(true); cancel('双方已确认，B 改用精简稿',who);
    } else {setVote(next); event(who,'已确认，等待另一方');}
  }
  function finish() {
    settle(); setPhase('end'); event('主持','结束路演'); look(6);
  }
  const controls = <>
    {ready || phase==='pause' ? <button className="lime" onClick={begin}>{ready?'开始路演':'继续'}</button> :
      live && <button onClick={()=>{settle();setPhase('pause');event('主持','暂停');}}>暂停</button>}
    {!ready && !ended && <button onClick={finish}>结束复盘</button>}
    {ended && <button onClick={()=>{if(confirm('重新开始会清空本场记录和未下载录音，继续吗？')) location.reload();}}>再来一场</button>}
  </>;
  const host = <section className="card">
    <div className="label">01　主持台 <span>预算与投影</span></div>
    <h2>{vote?'等待双方确认 · '+left+' 秒':short?'已留出 15 秒':started[1]?'讲者已上台':'借你 15 秒，可以吗？'}</h2>
    <p>{vote?'B 的预算从 55 秒调到 40 秒。双方确认前仍用原稿。':result || (started[1]?'已开始的段落不能再缩短。':'假设开场多用了 15 秒。试试删去 B 的例子，为结尾腾出时间。')}</p>
    <div className="actions">{vote ? <>
      <button className="solid" disabled={vote.host} onClick={()=>decide('host')}>{vote.host?'主持已确认':'主持确认'}</button>
      <button onClick={()=>cancel('主持撤回，保留原稿','主持')}>撤回</button>
      {view!==0 && <button onClick={()=>look(3)}>去讲者席 →</button>}</> :
      !ended && !started[1] && !short && <button className="solid" disabled={!live} onClick={propose}>提议缩短 15 秒</button>}
      {!ready && !ended && <button onClick={()=>look(5)}>查看投影 ↗</button>}</div>
    <div className="rule"/>
    <div className="label">公开页 <span>只展示标题与时间</span></div>
    <div className="actions">{parts.map(([name],i)=><button key={i} aria-pressed={slide===i} disabled={ended||!!vote}
      onClick={()=>{show(i);event('主持','公开第 '+(i+1)+' 页');}}>0{i+1} {name}</button>)}</div>
  </section>;
  function script(i:number) {
    return <section className="card">
      <div className="label">{names[i]} <span>{active===i && live?'正在发言':'讲稿'} · {clock(budget[i])}</span></div>
      <h2>{i===1 && vote?'保留例子，还是省略？':parts[i][1]}</h2>
      {i===1 && !short && <p className="cut">{vote?<del>{example}</del>:example}</p>}
      <p><b>必讲　</b>{parts[i][2]}</p>
      {i===1 && vote ? <div className="actions">
        <button className="solid" disabled={vote.member} onClick={()=>decide('member')}>{vote.member?'讲者已确认':'讲者确认'}</button>
        <button disabled={vote.member} onClick={()=>decide('member',false)}>拒绝，保留原稿</button>
        {view!==0 && <button onClick={()=>look(1)}>去主持台 →</button>}</div> :
        <div className="actions"><span>{i===1 && short?'精简稿':'完整稿'}</span>
          {!ended && active!==i && <button onClick={()=>switchTo(i)}>{ready?'指定为首位':'切换到我发言'}</button>}</div>}
    </section>;
  }
  const history = <section className="card">
    <div className="label">操作记录 <span>本场 {entries.length} 条</span></div>
    {!entries.length && <p>从开始路演、提议调整到确认换稿，每一步都会出现在这里。</p>}
    <ol>{entries.slice(view===6?0:-4).reverse().map(({time,who,text},i)=><li key={i}>
      <time>{clock(time)}</time><b>{who}</b><span>{text}</span></li>)}</ol>
  </section>;
  const evidence = <section className="card">
    <div className="label">工程拆解 <span>构建时统计</span></div>
    <h2>从一段稿件到多端同步</h2>
    <p>① 讲稿编译、必讲句与前置依赖校验<br/>② 会话状态、预算调度、分角色确认<br/>③ WebSocket 角色隔离与历史复盘</p>
    <p><b>{server}</b> 服务端 · <b>{web}</b> 前端 · <b>{core+plugins}</b> 基础包与插件文件</p>
    <p><b>{unit+integration+e2e}</b> 个测试文件　单元 {unit} / 集成 {integration} / 端到端 {e2e}</p>
    <small>统计 Python 和前端 TS/TSX 源文件及 test_*.py 文件，非测试通过数。分享版在浏览器内模拟协作，不连接项目服务器。</small>
  </section>;
  return <main>
    <header><div className="brand"><i>▥</i> Rehearsal <span>多角色体验台</span></div>
      <small>独立体验 · 操作只保留在当前页面</small></header>
    <nav aria-label="切换操作视角">{seats.map((name,i)=><button key={i} aria-pressed={i===view}
      onClick={()=>look(i)}>{name}{vote && (i===1&&!vote.host || i===3&&!vote.member) && ' ●'}</button>)}</nav>
    <article>
      <div className="top"><div><small>总控　 /　{ready?'准备中':live?'进行中':ended?'已结束':'已暂停'}　·　{ready?'首位':ended?'最后发言':'台上'} {names[active]}</small>
        <h1>{view===5?parts[slide][1]:view===6?'这一场，发生了什么？':vote?'两个人的决定，改变同一份讲稿':ready?'一场路演，所有角色由你操作':result||'把时间留给下一位'}</h1></div>
        <div className="clock">{clock(elapsed)} <span>/ 02:00</span></div></div>
      <div className="track">{budget.map((v,i)=><div key={i} style={{flex:v}} data-on={active===i}/>)}</div>
      <div className="top"><div className="handoff"><small>切换发言</small>{names.map((name,i)=><button key={i} aria-pressed={active===i}
        disabled={ended} onClick={()=>switchTo(i)}>{name.split(' ')[0]}　{budget[i]/1000}s</button>)}
        {short && <small>预留 15s</small>}</div><div className="actions">{controls}</div></div>
    </article>
    <DeviceAudio speaker={names[active]} name={names[active]} running={live}/>
    <div className="hint">{view===5?'总控中的投影预览，实际公开页仅显示下方内容。':view===6?'每位讲者的时间按真实计时累计，预留不代表实际节省。':
      vote?'在主持和 B 两席分别作决定。切换视角不会换人，交接发言会终止待确认提案。':
      '上方标签只切换视角。用深色区域的 A / B / C 交接发言，每次换人重新选择本机音频。'}</div>
    {view===5?<section className="projection"><small>0{slide+1}　/　03</small><h2>{parts[slide][1]}</h2><time>{clock(elapsed)}</time></section>:
      <div className="grid">{view===0?<>{host}{script(1)}{history}{evidence}</>:view===1?<>{host}{history}</>:view===6?
        <>{history}<div><section className="card">{names.map((name,i)=><p key={i}>{name}　{clock(used[i]+(i===active?elapsed-base:0))} / {clock(budget[i])}</p>)}</section>{evidence}</div></>:
        <>{script(member)}<section className="card"><div className="label">个人剩余时间</div>
          <h2 className="big">{clock(budget[member]-used[member]-(member===active?elapsed-base:0))}</h2>
          <p>{member===active?'当前选中的发言人':'候场中 · 当前台上 '+names[active]}</p>
          <button onClick={()=>look(0)}>返回全场</button></section></>}</div>}
  </main>;
}
createRoot(document.getElementById('root')!).render(<Director/>);
