import { useMemo, useRef, useState } from 'react';
import type { EventEnvelope, ReplayBundle } from '../../../../packages/contracts/types';
import { formatClock } from '../base/api';
import { buildTimeline, lanes, type Entry, type Lane } from './timeline';
import './tokens.css';
import './studio.css';

type Props = {
  bundle: ReplayBundle;
  locate?: (event: EventEnvelope) => void;
  listen?: (time: number) => void;
};

function timecode(ms: number) {
  return formatClock(ms) + '.' + String(Math.floor(ms % 1000)).padStart(3, '0');
}

export default function ReplayStudio({ bundle, locate, listen }: Props) {
  const timeline = useMemo(() => buildTimeline(bundle), [bundle]);
  const { duration, entries, speech, available } = timeline;
  const [zoom, setZoom] = useState(1);
  const [index, setIndex] = useState(0);
  const [position, setPosition] = useState(0);
  const scroll = useRef<HTMLDivElement>(null);
  const selected = entries[index];
  const percent = (time: number) => duration ? 100 * time / duration : 0;
  function select(item: Entry, time = item.time) {
    setIndex(entries.indexOf(item));
    setPosition(time);
    const box = scroll.current;
    if (box) box.scrollLeft = (box.scrollWidth - 68) * percent(time) / 100 - box.clientWidth / 2;
  }
  function seek(time: number) {
    if (!entries.length) return;
    const nearest = entries.reduce((a, b) => Math.abs(a.time - time) <= Math.abs(b.time - time) ? a : b);
    select(nearest, time);
  }
  const playable = available && timeline.media.some(m =>
    m.kind === 'audio' && m.available && m.start_ms <= position && position < m.end_ms);
  return <section className="experience" aria-label="多轨复盘">
    <div className="xp-panel">
      <div className="xp-heading">
        <h2>多轨时间轴</h2>
        <label className="xp-range">缩放
          <input aria-label="时间轴缩放" type="range" min="1" max="8" value={zoom}
            onChange={e => setZoom(e.target.valueAsNumber)} />{zoom}×
        </label>
      </div>
      {!available && <p className="xp-alert">{bundle.redacted ? '原音已删除' : '无可回听录音'}，仍可定位事件和转录。</p>}
      <label className="xp-range xp-seek">
        <time>{timecode(position)}</time>
        <input aria-label="拖动定位时间" type="range" min="0" max={duration} step="1" value={position}
          aria-valuetext={timecode(position)} onChange={e => seek(e.target.valueAsNumber)} />
        <time>{timecode(duration)}</time>
      </label>
      <div className="xp-viewport" ref={scroll}>
        <div style={{ width: zoom * 100 + '%', minWidth: 540 * zoom }}>
          {(Object.keys(lanes) as Lane[]).map(lane => {
            const items = entries.filter(entry => entry.lane === lane);
            return <div className="xp-lane" key={lane}>
              <span>{lanes[lane]}</span>
              <div className={'xp-track xp-' + lane}>
                {!items.length && <small>无记录</small>}
                {items.map(item => <button type="button" key={item.event?.seq ?? entries.indexOf(item)}
                  title={timecode(item.time) + ' · ' + item.title}
                  aria-label={lanes[lane] + ' ' + timecode(item.time) + ' ' + item.title}
                  aria-pressed={selected === item} onClick={() => select(item)}
                  style={{ left: 'min(calc(100% - 12px), ' + percent(item.time) + '%)',
                    width: percent(item.end - item.time) + '%' }} />)}
                <i style={{ left: percent(position) + '%' }} />
              </div>
            </div>;
          })}
        </div>
      </div>
      {selected ? <>
        <div className="xp-switcher">
          <button type="button" disabled={index === 0} onClick={() => select(entries[index - 1])}>上一条</button>
          <select aria-label="选择时间轴事件" value={index} onChange={e => select(entries[Number(e.target.value)])}>
            {entries.map((entry, i) => <option key={i} value={i}>
              {timecode(entry.time)} · {lanes[entry.lane]} · {entry.title}
            </option>)}
          </select>
          <button type="button" disabled={index === entries.length - 1} onClick={() => select(entries[index + 1])}>下一条</button>
        </div>
        <div className="xp-evidence" aria-live="polite">
          <strong>{selected.title}</strong> · {timecode(selected.time)}{selected.event && ' · #' + selected.event.seq}
          {selected.detail && <p>{selected.detail}</p>}
          <div className="xp-controls">
            {[...new Set(selected.evidence)].map(key => {
              const target = speech.get(key);
              return <button key={key} disabled={!target} onClick={() => target && select(target)}>
                {target ? '转录证据 ' + timecode(target.time) : '缺少证据'} · {key}
              </button>;
            })}
            {selected.event && locate && <button onClick={() => locate(selected.event!)}>定位到事件列表</button>}
            {listen && available && <button disabled={!playable} onClick={() => listen(position)}>
              {playable ? '从此处回听' : '此处无录音'}
            </button>}
          </div>
        </div>
      </> : <p>暂无可定位事件</p>}
    </div>
  </section>;
}
