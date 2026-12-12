import type { Claim, CoverageStatus, EventEnvelope, ReplayBundle } from '../../../../packages/contracts/types';

type Stat = {
  claim: Claim; status: CoverageStatus; repeatCount: number; duration: number | null;
  evidence: Extract<EventEnvelope, { type: 'speech.final' }>[]; decision?: EventEnvelope;
};
export type Mapping = ReadonlyMap<string, string | null>;

function stats(bundle: ReplayBundle) {
  const data = new Map<string, Stat>();
  const seen = new Map<string, Set<string>>();
  const chunks = new Map<string, Stat['evidence'][number]>();
  for (const claim of bundle.plan.claims) {
    if (data.has(claim.id)) throw new Error('论点编号重复');
    data.set(claim.id, { claim, status: 'UNSEEN', repeatCount: 0, duration: null, evidence: [] });
    seen.set(claim.id, new Set());
  }
  for (const event of [...bundle.events].sort((a, b) => a.seq - b.seq)) {
    if (event.type === 'speech.final') {
      const chunk = event.payload.chunk;
      if (chunks.has(chunk.chunk_id) || chunk.kind !== 'final') throw new Error('转录证据异常');
      chunks.set(chunk.chunk_id, event);
    }
    if (event.type !== 'coverage.changed') continue;
    const { claim_id, record } = event.payload;
    const row = data.get(claim_id);
    const used = seen.get(claim_id);
    if (!row || !used) throw new Error('论点编号无效');
    const ids = new Set(record.evidence_chunk_ids);
    const evidence = Array.from(ids).flatMap(id => chunks.get(id) ?? []);
    if (row.status === 'COVERED' && record.status === 'COVERED' &&
        evidence.some(item => !used.has(item.payload.chunk.chunk_id))) row.repeatCount++;
    evidence.forEach(item => used.add(item.payload.chunk.chunk_id));
    row.status = record.status;
    row.decision = event;
    row.evidence = evidence;
    // Measure the union of intervals, not the sum of possibly overlapping chunks.
    let total = 0, end = 0;
    const ranges = evidence.map(item => item.payload.chunk).sort((a, b) => a.start_ms - b.start_ms);
    for (const chunk of ranges) {
      total += Math.max(0, chunk.end_ms - Math.max(chunk.start_ms, end));
      end = Math.max(end, chunk.end_ms);
    }
    row.duration = ranges.length && ranges.length === ids.size && ranges.every(c => c.end_ms > c.start_ms) ? total : null;
  }
  return data;
}

function compare(first?: Stat, second?: Stat) {
  if (!first || !second || first.status === 'UNCERTAIN' || second.status === 'UNCERTAIN') return '未知';
  if (second.status === 'COVERED') {
    if (first.status !== 'COVERED') return '新增覆盖';
    if (second.repeatCount > first.repeatCount) return '重复增加';
  } else if (first.status === 'COVERED') {
    return second.claim.mandatory ? '必讲漏讲' : '可选未覆盖';
  }
  return '覆盖无变化';
}

export function compareReplays(first: ReplayBundle, second: ReplayBundle, mapping: Mapping = new Map()) {
  if (first.plan.project_id !== second.plan.project_id) throw new Error('仅支持同项目对比');
  const a = stats(first), b = stats(second);
  const reserved = new Set<string>();
  for (const [key, target] of mapping) {
    if (!b.has(key) || (target !== null && (!a.has(target) || reserved.has(target)))) throw new Error('论点对应关系无效');
    if (target !== null) reserved.add(target);
  }
  const row = (left?: Stat, right?: Stat) => ({
    left, right, classification: compare(left, right),
    delta: left?.duration != null && right?.duration != null ? right.duration - left.duration : null,
  });
  const rows = Array.from(b, ([key, item]) => {
    const manual = mapping.get(key);
    const match = manual === undefined
      ? (!reserved.has(key) && a.get(key)?.claim.text === item.claim.text ? key : null)
      : manual;
    if (match !== null) reserved.add(match);
    return row(match === null ? undefined : a.get(match), item);
  });
  for (const [key, item] of a) if (!reserved.has(key)) rows.push(row(item));
  return rows;
}
