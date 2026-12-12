// Run with node src/apps/web/standalone/export-demo.mjs. Vite library builds inline local images.
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import { build } from 'vite';
import react from '@vitejs/plugin-react';

const root = fileURLToPath(new URL('../', import.meta.url));
const target = new URL('../../../../product/interactive/', import.meta.url);
// The portable HTML redistributes the React runtime, including React DOM and Scheduler.
const licenses = await Promise.all(['react', 'react-dom', 'scheduler'].map(async name => {
  const text = await readFile(new URL('../node_modules/' + name + '/LICENSE', import.meta.url), 'utf8');
  return text.replaceAll('\r\n', '\n').trim();
}));
const notice = [...new Set(licenses)].join('\n\n');
const result = await build({
  root, configFile: false, plugins: [react()], publicDir: false,
  define: { 'process.env.NODE_ENV': JSON.stringify('production') },
  build: {
    write: false,
    lib: { entry: 'src/demo/Offline.tsx', name: 'RehearsalDemo', formats: ['iife'] },
  },
});
const { output } = Array.isArray(result) ? result[0] : result;
const js = output.find(file => file.type === 'chunk').code;
const css = output.find(file => file.fileName.endsWith('.css')).source;
if (output.length !== 2 || js.includes('</script>')) throw Error('Check standalone resources before export');
await mkdir(target, { recursive: true });
await writeFile(new URL('Rehearsal.html', target), `<!doctype html>
<!-- Third-party software: React, React DOM, Scheduler
${notice}
-->
<html lang="zh-CN"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Rehearsal · 星际旅行指南 · 互动演示</title><style>${css}</style></head>
<body><div id="root"></div><script>${js}</script></body></html>`);
