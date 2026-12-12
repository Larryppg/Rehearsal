import type { EventEnvelope, ReplayBundle } from '../../../../packages/contracts/types';
import { formatClock } from '../base/api';
import { phaseLabel } from '../base/connection';
import { audioTracks } from '../base/replayMedia';

export const lanes = {
  phase: '会话', speaker: '发言人', speech: '转录', coverage: '论点', slide: '公开页',
  eta: '预测', intervention: '干预', gap: '缺口', media: '录音',
};
export type Lane = keyof typeof lanes;
export type Entry = {
  lane: Lane; time: number; end: number; title: string; detail: string; event?: EventEnvelope;
  evidence?: string[];
};

export const statusLabel = { UNSEEN: '未讲', COVERED: '已讲', PARTIAL: '部分', UNCERTAIN: '存疑' };

export function buildTimeline(bundle: ReplayBundle) {
  const { plan } = bundle;
  const speaker = (id: string | null) => plan.members.find(person => person.id === id)?.display_name ?? '身份未知';
  const entries: Entry[] = [];
  const speech = new Map<string, Entry>();
  let duration = 0;
  for (const event of bundle.events) {
    const add = (lane: Lane, title: string, detail = '', time = event.t_session_ms, end = time, evidence?: string[]) => {
      const entry = { lane, time, end, title, detail, event, evidence };
      entries.push(entry);
      return entry;
    };
    duration = Math.max(duration, event.t_session_ms);
    switch (event.type) {
      case 'session.created': add('phase', '创建会话'); break;
      case 'session.phase':
        add('phase', phaseLabel[event.payload.phase], event.payload.active_speaker ? speaker(event.payload.active_speaker) : '');
        break;
      case 'speaker.requested':
        add('speaker', '申请发言 · ' + speaker(event.payload.speaker_id), event.payload.reason);
        break;
      case 'speaker.changed':
        add('speaker', speaker(event.payload.speaker_id), event.payload.reason, undefined, undefined,
          event.payload.evidence_chunk_ids);
        break;
      case 'identity.changed': add('speaker', '身份线索', event.payload.reason); break;
      case 'speech.final': {
        const { chunk, confirmed_speaker } = event.payload;
        if (chunk.kind !== 'final') break;
        const title = chunk.source_id === 'test-audio-file' ? '测试音频文件' : speaker(confirmed_speaker);
        speech.set(chunk.chunk_id, add('speech', title, chunk.text, chunk.start_ms, chunk.end_ms));
        break;
      }
      case 'coverage.changed': {
        const { claim_id, record } = event.payload;
        const text = plan.claims.find(claim => claim.id === claim_id)?.text ?? '';
        add('coverage', claim_id + ' · ' + statusLabel[record.status], text, undefined, undefined, record.evidence_chunk_ids);
        break;
      }
      case 'slide.changed': {
        const slide = plan.slides.find(item => item.id === event.payload.slide_id);
        add('slide', slide ? '第 ' + (slide.order + 1) + ' 页' : '关闭公开页', slide?.public_title);
        break;
      }
      case 'eta.updated':
        add('eta', '预计剩余时间', event.payload.estimates.map(item =>
          (item.member_id === null ? '团队' : speaker(item.member_id)) + ' · ' +
          (item.confidence === 'LOW' ? '样本不足' : formatClock(item.low_ms) + '–' + formatClock(item.high_ms))
        ).join(' / ') || '暂无估计');
        break;
      case 'audio.gap':
        add('gap', '音频缺口', event.payload.reason, event.payload.start_ms, event.payload.end_ms);
        break;
      case 'session.recovered': add('gap', '会话恢复', event.payload.reason); break;
      case 'audio.consent_changed':
        add('intervention', event.payload.allowed ? '同意采音' : '停止采音', event.payload.record_audio ? '允许保存原音' : '不保存原音');
        break;
      case 'privacy.redacted':
        add('intervention', '删除原音', event.payload.reason);
        break;
      case 'cursor.changed':
        add('intervention', '讲稿定位', event.payload.reason, undefined, undefined, event.payload.evidence_chunk_ids);
        break;
      case 'proposal.changed':
      case 'schedule.applied':
        add('intervention', event.type === 'schedule.applied' ? '应用调整' : '调整提案', event.payload.proposal.explanation);
        break;
      case 'asr.changed': add('intervention', '识别状态', event.payload.reason); break;
      case 'tracking.changed': add('intervention', '跟稿状态', event.payload.reason); break;
      case 'feedback.added': add('intervention', '观众反馈', event.payload.text); break;
    }
  }
  const media = audioTracks(bundle);
  for (const item of media) {
    entries.push({ lane: 'media', time: item.start_ms, end: item.end_ms,
      title: item.available ? '已保存录音' : '录音不可用', detail: formatClock(item.start_ms) + '–' + formatClock(item.end_ms) });
  }
  for (const item of entries) duration = Math.max(duration, item.end);
  entries.sort((a, b) => a.time - b.time || (a.event?.seq ?? 0) - (b.event?.seq ?? 0));
  return { entries, speech, duration, media, available: media.some(item => item.available) };
}
