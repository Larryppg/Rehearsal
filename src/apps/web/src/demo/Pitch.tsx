import { useEffect, useRef, useState } from 'react';
import { DemoEntry } from './Roadshow';
import './pitch.css';

export const rule = '预约开始后 10 分钟内未签到，系统会自动释放座位。';
export const conclusion = '我们建议先在一间自习室试点，用座位实际使用率检验效果。';
const people = ['A · 开场','B · 方案','C · 演示','D · 结论'];
const old = ['02:30','02:30','03:00','02:00'];
const next = ['03:10','02:10','02:45','01:55'];
const edits = ['开场已多讲 40 秒','省去小林找座位的例子','只演示主流程','缩短致谢，保留试点结论'];
const captions = [
  '四名同学，十分钟。前面多讲了 40 秒，最后一位怎么办？',
  '他们在黑客松路演自习室预约项目。开场同学临时讲起自己找座位的经历。',
  '照这样讲下去，结尾就要被挤掉 40 秒。',
  '从队友事先审核过的短稿里，能找回这 40 秒。',
  '例子可以省，规则得留着。下一位还要演示座位怎样重新开放。',
  '主持和四位讲者都同意，大家才换稿。拒绝就照原稿讲。',
  '结论讲完了，签到规则也讲到了。下一轮，可以先把开场故事讲短。',
];
const clock = (n: number) => String(Math.floor(n/60)).padStart(2,'0') + ':' + String(Math.floor(n%60)).padStart(2,'0');

function Team({ change = false }: {change?: boolean}) {
  return <div className="pitch-team">{people.map((name,i) => <div key={name}>
    <b>{name}</b><span>{old[i]}{change && <> → <strong>{next[i]}</strong></>}</span>
    {change && <small>{edits[i]}{i > 0 && <em> −{[0,20,15,5][i]} 秒</em>}</small>}
  </div>)}</div>;
}

type Choice = '同意' | '已拒绝' | '已撤回';
export function Pitch({ exit }: {exit: () => void}) {
  const [time,setTime] = useState(0);
  const [play,setPlay] = useState(true);
  const [manual,setManual] = useState(false);
  const [more,setMore] = useState(false);
  const [choice,setChoice] = useState<{at:number; value:Choice}>();
  const stage = [5,12,20,30,42,50,61].findIndex(end => time < end);
  const done = time === 60;
  const result = choice && choice.at <= time ? choice.value : !manual && time >= 48 ? '同意' :
    time >= 50 ? '已过期' : '';
  const accepted = result === '同意';
  const deciding = stage === 5 && !result;
  const running = play && !done && !more;
  useEffect(() => {
    if (!running) return;
    const id = window.setInterval(() => setTime(t => Math.min(60,Math.round(t*10+1)/10)),100);
    return () => clearInterval(id);
  },[running]);
  function retry(at: number) {
    setTime(at); setPlay(!at); setChoice(undefined); setMore(false); setManual(!!at);
  }
  function decide(value: Choice) {
    if (!deciding) return;
    setManual(true); setChoice({at:time,value}); setMore(false); setPlay(true);
  }
  useEffect(() => {
    function keyboard(e: KeyboardEvent) {
      if (e.key === 'Escape') { e.preventDefault(); if (more) setMore(false); else exit(); }
      if (e.key === ' ' && !(e.target instanceof HTMLButtonElement)) {
        e.preventDefault(); setPlay(p => !p);
      }
    }
    window.addEventListener('keydown',keyboard);
    return () => window.removeEventListener('keydown',keyboard);
  });
  const elapsed = time < 5 ? 0 : time < 12 ? (time-5)*190/7 : time < 50 ? 190 :
    Math.min(1,(time-50)/7) * ((accepted ? 598 : 640)-190) + 190;
  return <section className="pitch">
    <header><strong>Rehearsal</strong><span>SIMULATION · 模拟</span>
      <button onClick={exit}>退出演示</button></header>
    <div className="pitch-content" key={stage}>
      <div className="pitch-kicker">黑客松路演　/　自习室预约　·　{stage+1} / 7</div>
      {stage === 0 && <>
        <h1>四个人，只有 <em>10 分钟</em></h1>
        <Team/><p>最后一位要讲完试点结论。</p>
      </>}
      {stage === 1 && <>
        <h1>A 临时讲起了找座位的经历</h1>
        <article><small>{time<9 ? '临时识别 · 讲稿位置不动' : '已定稿 · 确认位置更新'}</small>
          <p><mark>{time<9 ? '自习室明明有空位，预约页面却显示已满。' : '上周，我背着电脑找了三层楼。'}</mark></p>
          <p>模拟发言　上周，我背着电脑找了{time<9 ? '……' : '三层楼。'}</p></article>
      </>}
      {stage === 2 && <>
        <h1>留给结论的时间少了</h1>
        <div className="pitch-hero"><span><small>按原稿预计</small>10:40</span><em>超时 40 秒</em></div>
        <div className="pitch-limit"/><p>限时 10:00　·　开场已用 03:10</p>
      </>}
      {stage === 3 && <>
        <h1>三份短稿，腾出 <em>40 秒</em></h1><Team change/><p>已审核的备选方案 · 还没有换稿</p>
      </>}
      {stage === 4 && <article className="pitch-phone">
        <small>B · 方案　/　候场手机</small>
        <h2>02:30 → 02:10</h2><del>小林跑了三层楼，却一直等不到预约名额。</del>
        <p>下一句必须讲</p><strong>{rule}</strong>
        <p>C 将演示这个座位怎样重新开放。</p>
      </article>}
      {stage === 5 && (deciding ? <>
        <h1>还差 D 的最后一票</h1>
        <article><small>主持、A、B、C 已同意</small>
          <h2>4 / 5　原稿仍有效</h2><p>D · 缩短 5 秒致谢，保留试点结论。四人的预算一起调整。</p>
          {!more && <div className="pitch-vote"><button onClick={() => decide('已拒绝')}>保留原稿</button>
          <button className="primary" onClick={() => decide('同意')}>同意调整</button></div>}
          <small>{manual ? '已接管 · 到期保留原稿' : '导览将模拟 D 同意'} · 还剩 {Math.ceil((manual ? 50 : 48)-time)} 秒</small>
        </article></> : <>
        <h1>{accepted ? '5 / 5　全队已换稿' : result + ' · 原稿继续有效'}</h1>
        <h2>{accepted ? '调整后计划 10:00' : '按原稿预计 10:40'}</h2>
        <p>B · {accepted ? '跳过例子，直接讲签到规则' : '按原稿先讲小林的例子'}</p>
      </>)}
      {stage === 6 && <>
        <h1>{time < 57 ? 'D · 试点结论' : accepted ? '模拟结束 09:58' : result + ' · 模拟结束 10:40'}</h1>
        <article><strong>{conclusion}</strong>
          <p>B 的模拟定稿　{rule}</p>
          <small>{accepted ? '原稿预计 10:40　→　新计划 10:00　·　全员同意' : '原稿预计 10:40　·　' + result + '，保留原稿和预算'}</small></article>
        {done && <div className="pitch-vote"><button onClick={() => retry(42)}>回到决策点</button><button className="primary" onClick={() => retry(0)}>再看一次</button></div>}
      </>}
    </div>
    <div className="pitch-caption">{stage === 6 && !accepted ? '没有达成一致，大家继续用原稿。本轮超时，下一轮先缩短开场故事。' : captions[stage]}</div>
    <footer>
      <span>讲台节选 {clock(elapsed)}</span>
      <label>演示 {clock(time)} / 01:00<input aria-label="演示进度" type="range" min="0" max="60" step="0.1" value={time}
        onChange={e => {setTime(e.target.valueAsNumber);setPlay(false);setMore(false);}}/></label>
      {!done && !more && <button onClick={() => setPlay(!play)}>{play ? '暂停' : '继续'}</button>}
      {!done && <button aria-expanded={more} onClick={() => setMore(!more)}>{more ? '收起' : '更多'}</button>}
      {more && <div className="pitch-menu">
        {!result && <button onClick={() => {setManual(true);setMore(false);setPlay(false);}}>我来决定</button>}
        {deciding && <button onClick={() => decide('已撤回')}>主持撤回</button>}
        {!deciding && <button onClick={() => retry(42)}>回到决策点</button>}
        <button onClick={() => retry(0)}>重新播放</button>
      </div>}
    </footer>
  </section>;
}

export function Welcome({team,disabled=false,login=false}: {team?: React.ReactNode;disabled?: boolean;login?: boolean}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [open,setOpen] = useState(false);
  return <div className="welcome">
    <div className="welcome-tag">四人路演　/　10 分钟</div>
    <h1 aria-label="Rehearsal · 队友讲超时了，你的结论还讲得完吗？">队友讲超时了，<br/>你的结论还讲得完吗？</h1>
    <p>Rehearsal 跟着发言估时，找出可以讲短的段落。大家确认后，一起换稿。</p>
    <div className="welcome-actions">{team}<button className={team ? '' : 'primary'} disabled={disabled}
      onClick={() => {setOpen(true);dialog.current?.showModal();}}>看 60 秒演示</button>
      {login && <button onClick={() => document.getElementById('host-secret')?.focus()}>开始团队排练</button>}</div>
    <dialog className="tour-modal" aria-label="四人路演" ref={dialog} onClose={() => setOpen(false)}>
      {open && <Pitch exit={() => dialog.current?.close()}/>}
    </dialog>
    <details><summary>自由探索 · 星际旅行多视角</summary><DemoEntry disabled={disabled}/></details>
  </div>;
}
