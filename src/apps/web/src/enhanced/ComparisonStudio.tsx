import { useEffect, useMemo, useState } from 'react';
import type { EventEnvelope, ReplayBundle } from '../../../../packages/contracts/types';
import { formatClock } from '../base/api';
import { compareReplays, type Mapping } from './compare';
import { statusLabel } from './timeline';
import './tokens.css';
import './studio.css';

type Pair = {
  first: ReplayBundle; second: ReplayBundle;
  locate?: (event: EventEnvelope) => void;
};

const duration = (ms: number | null) => ms === null ? '未知' : Number((ms / 1000).toFixed(3)) + ' 秒';

export function ComparisonStudio({ first, second, locate }: Pair) {
  const [mapping, setMapping] = useState<Mapping>(new Map());
  const [evidence, setEvidence] = useState<{ item: EventEnvelope; current: boolean }>();
  const rows = useMemo(() => compareReplays(first, second, mapping), [first, second, mapping]);
  const reserved = new Set(mapping.values());
  const modified = rows.filter(row => row.classification !== '覆盖无变化').length;
  const reference = evidence?.item;
  return <>
    <p className="xp-note">对照轮 {formatClock(first.events.at(-1)?.clock.elapsed_ms ?? 0)} → 本轮 {formatClock(second.events.at(-1)?.clock.elapsed_ms ?? 0)}
      {' · '}{modified} 项差异或待核对。仅自动匹配编号和文本相同的论点。时长按转录证据的时间区间计算。</p>
    {!rows.length ? <p>讲稿未设置论点，无法逐项比较。</p> :
      <div className="xp-diff">
        <table><thead><tr><th>对照轮</th><th>本轮</th><th>变化</th><th>证据</th></tr></thead>
          <tbody>{rows.map(({ left, right, classification, delta }) => <tr
            key={right ? 'current-' + right.claim.id : 'old-' + left!.claim.id}>
            {[left, right].map((item, index) => <td key={index}>{item ? <>
              <strong>{item.claim.id} · {item.claim.mandatory ? '必讲' : '可选'} · {statusLabel[item.status]}</strong>
              <p>{item.claim.text}</p>
              <small>证据时长 {duration(item.duration)} · 重复 {item.repeatCount} 次</small>
            </> : '未对应'}</td>)}
            <td>
              <strong className={classification === '覆盖无变化' ? 'xp-note' : 'xp-alert'}>{classification}</strong>
              {delta !== null && <p>{delta > 0 && '+'}{duration(delta)}</p>}
              {right && <select aria-label={'对应论点 ' + right.claim.id} value={mapping.get(right.claim.id) === null
                ? 'skip' : mapping.has(right.claim.id) ? 'id-' + mapping.get(right.claim.id) : 'auto'}
                onChange={e => {
                  const value = e.target.value;
                  const next = new Map(mapping);
                  if (value === 'auto') next.delete(right.claim.id);
                  else next.set(right.claim.id, value === 'skip' ? null : value.slice(3));
                  setMapping(next);
                  setEvidence(undefined);
                }}>
                <option value="auto">自动对应</option><option value="skip">不对应</option>
                {first.plan.claims.map(claim => <option key={claim.id} value={'id-' + claim.id}
                  disabled={reserved.has(claim.id) && mapping.get(right.claim.id) !== claim.id}>
                  {claim.id} · {claim.text.slice(0, 32)}
                </option>)}
              </select>}
            </td>
            <td>{[left, right].map((item, index) => {
              if (!item?.decision) return null;
              const links = item.evidence.length ? item.evidence : [item.decision];
              return links.map(event => <button key={index + '-' + event.seq} onClick={() => {
                setEvidence({ item: event, current: !!index });
                requestAnimationFrame(() => document.getElementById('xp-compare-evidence')?.focus());
              }}>{index ? '本轮' : '对照'} · {event.type === 'speech.final' ? event.payload.chunk.chunk_id : '记录 #' + event.seq}</button>);
            })}</td>
          </tr>)}</tbody>
        </table>
      </div>}
    {reference && <div className="xp-evidence" id="xp-compare-evidence" tabIndex={-1}>
      <strong>{evidence.current ? '本轮' : '对照轮'} · #{reference.seq} · {formatClock(reference.type === 'speech.final'
        ? reference.payload.chunk.start_ms : reference.t_session_ms)}</strong>
      <p>{reference.type === 'speech.final' ? reference.payload.chunk.text :
        reference.type === 'coverage.changed' && (reference.payload.record.reason || '已记录论点状态，无关联转录')}</p>
      {locate && (evidence.current ? <button onClick={() => locate(reference)}>查看本轮事件</button> :
        <a href={'/sessions/' + reference.session_id + '/replay#event-' + reference.seq}>查看对照轮事件</a>)}
    </div>}
  </>;
}

type Choice = { id: string; label: string };
type Props = {
  bundle: ReplayBundle; choices: () => Promise<Choice[]>;
  load: (id: string) => Promise<ReplayBundle>; locate: (event: EventEnvelope) => void;
};

export default function ComparisonPanel({ bundle, choices, load, locate }: Props) {
  const [options, setOptions] = useState<Choice[]>();
  const [selected, setSelected] = useState('');
  const [other, setOther] = useState<ReplayBundle>();
  const [error, setError] = useState(false);
  useEffect(() => {
    let current = true;
    choices().then(items => { if (current) setOptions(items); }).catch(() => { if (current) setError(true); });
    return () => { current = false; };
  }, [choices]);
  useEffect(() => {
    if (!selected) return;
    let current = true;
    load(selected).then(value => {
      if (value.plan.project_id !== bundle.plan.project_id || value.events[0]?.session_id !== selected ||
          value.source !== bundle.source) throw new Error();
      if (current) setOther(value);
    }).catch(() => { if (current) setError(true); });
    return () => { current = false; };
  }, [selected, bundle, load]);
  return <section className="experience" aria-label="排练对比">
    <div className="xp-panel">
      <div className="xp-heading"><h2>跨轮对比</h2>
        {options && options.length > 0 && <select aria-label="选择对照轮" value={selected} onChange={e => {
          setSelected(e.target.value);
          setOther(undefined);
          setError(false);
        }}>
          <option value="">选择同项目的另一轮</option>
          {options.map(item => <option key={item.id} value={item.id}>{item.label}</option>)}
        </select>}
      </div>
      {error ? <p className="xp-alert" role="status">无法读取对照轮，可重新选择或继续使用基础复盘。</p> :
        !options || (selected && !other) ? <p>正在读取对照数据…</p> :
        !options.length ? <p className="xp-note">最近的会话中暂无同项目、同来源的其他已结束排练。</p> :
        other && <ComparisonStudio first={other} second={bundle} locate={locate} />}
    </div>
  </section>;
}
