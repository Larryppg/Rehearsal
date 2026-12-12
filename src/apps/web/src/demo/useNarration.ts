import { useEffect, useEffectEvent, useState } from 'react';

// Only a device voice may speak the bundled sample. Never send text to a remote voice.
function localVoices() {
  return window.speechSynthesis?.getVoices().filter(voice =>
    voice.localService && /^zh[-_](CN|Hans)/i.test(voice.lang)) ?? [];
}

export function useNarration(text: string, speaker: number, speed: number, autoplay: boolean, fraction: number) {
  const [voices, setVoices] = useState(localVoices);
  const [enabled, setEnabled] = useState(autoplay);
  const voice = voices[speaker % voices.length];
  // Read the current offset only on cue changes or resume, not on every animation tick.
  const remainingWords = useEffectEvent(() => text.slice(Math.floor(text.length * fraction)));
  useEffect(() => {
    const synth = window.speechSynthesis;
    if (!synth) return;
    function update() { setVoices(localVoices()); }
    synth.addEventListener('voiceschanged', update);
    update();
    return () => synth.removeEventListener('voiceschanged', update);
  }, []);

  useEffect(() => {
    if (!enabled || !text || !voice) return;
    const words = remainingWords();
    if (!words) return;
    const utterance = new SpeechSynthesisUtterance(words);
    utterance.voice = voice;
    utterance.lang = voice.lang;
    utterance.rate = 1.42 * speed;
    utterance.onerror = () => setEnabled(false);
    window.speechSynthesis.speak(utterance);
    return () => {
      utterance.onerror = null;
      window.speechSynthesis.cancel();
    };
  }, [text, voice, speaker, enabled, speed]);

  return { available: !!voice, enabled, toggle: () => setEnabled(value => !value) };
}
