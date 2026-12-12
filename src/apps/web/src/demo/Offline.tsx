import { createRoot } from 'react-dom/client';
import '../base/style.css';
import './cover.css';
import { DemoEntry } from './Roadshow';
import { slides } from './tour';

createRoot(document.getElementById('root')!).render(
  <main className="tour-cover">
    <div>
      <b>Rehearsal　/　SIMULATION</b>
      <h1>台上多讲了 40 秒。<br />你愿意删掉下一段的例子吗？</h1>
      <p>跟着同一场演讲，看看主持人怎样调时间、队友怎样换稿，台下又看到了什么。</p>
      <DemoEntry />
      <small>全程离线 · 支持本机中文旁白 · 无需安装</small>
    </div>
    <div className="tour-cover-art">
      {slides.map(slide => <img key={slide.name} src={slide.poster} alt={slide.name + ' 旅行海报'} />)}
      <small>Visions of the Future · Courtesy NASA/JPL-Caltech</small>
    </div>
  </main>,
);
