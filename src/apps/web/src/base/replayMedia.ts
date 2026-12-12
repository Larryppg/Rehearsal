import type { ReplayBundle } from '../../../../packages/contracts/types';

export function audioTracks(bundle: ReplayBundle) {
  const removed = new Set<string>();
  let redactionKnown = false;
  for (const event of bundle.events) {
    if (event.type === 'privacy.redacted') {
      redactionKnown = true;
      event.payload.media_ids.forEach(id => removed.add(id));
    }
  }
  if (bundle.redacted && !redactionKnown) return [];
  return bundle.media.filter(m => m.kind === 'audio' && !removed.has(m.id) && m.end_ms > m.start_ms);
}
