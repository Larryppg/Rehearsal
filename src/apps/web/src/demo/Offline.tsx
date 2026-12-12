import { createRoot } from 'react-dom/client';
import '../base/style.css';
import { Welcome } from './Pitch';

createRoot(document.getElementById('root')!).render(
  <main className="pitch-cover">
    <b>Rehearsal　/　SIMULATION · 模拟</b>
    <Welcome/>
    <small>全程离线 · 双击即可观看 · 无需麦克风</small>
  </main>,
);
