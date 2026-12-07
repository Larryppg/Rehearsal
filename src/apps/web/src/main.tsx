import { useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';

function App() {
  const [status, setStatus] = useState('连接服务器…');
  useEffect(() => {
    const controller = new AbortController();
    fetch('/api/v1/health', { signal: controller.signal })
      .then((res) => {
        if (!res.ok) throw new Error('Health check failed');
        return res.json();
      })
      .then(({ version }) => setStatus(`服务器已连接 · v${version}`))
      .catch(() => {
        if (!controller.signal.aborted) setStatus('无法连接服务器');
      });
    return () => controller.abort();
  }, []);
  return <main><h1>Rehearsal</h1><p role="status">{status}</p></main>;
}

createRoot(document.getElementById('root')!).render(<App />);
