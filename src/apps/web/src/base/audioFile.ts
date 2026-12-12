export const TEST_AUDIO_SOURCE = 'test-audio-file';
export const TEST_AUDIO_FORMATS = '.wav,.mp3';

export async function decodeTestAudio(file: File, context: AudioContext): Promise<AudioBuffer> {
  if (!/\.(wav|mp3)$/i.test(file.name)) throw new Error('请选择 WAV 或 MP3 文件。');
  if (file.size > 50 * 1024 * 1024) throw new Error('测试音频不能超过 50 MB。');

  let buffer: AudioBuffer;
  try {
    buffer = await context.decodeAudioData(await file.arrayBuffer());
  } catch {
    throw new Error('无法读取这段音频，请换一个可播放的 WAV 或 MP3 文件。');
  }
  if (buffer.duration > 600) throw new Error('测试音频不能超过 10 分钟。');
  return buffer;
}
