import { build, defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import { readFileSync, readdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

function count(folder: string, pattern: RegExp): number {
  const dir = fileURLToPath(new URL('../../' + folder, import.meta.url));
  return readdirSync(dir, { recursive: true, encoding: 'utf8' })
    .filter(file => pattern.test(file.replaceAll('\\', '/'))).length;
}

const define = {
    __PITCH_COUNTS__: JSON.stringify([
      count('apps/server/rehearsal', /\.py$/), count('apps/web/src', /\.tsx?$/),
      ...['unit', 'integration', 'e2e'].map(name => count('tests/' + name, /(^|\/)test_[^/]+\.py$/)),
      count('packages', /\.py$/), count('plugins', /\.py$/),
    ]),
    'process.env.NODE_ENV': JSON.stringify('production'),
};

async function directorPage() {
  const licenses = ['react', 'react-dom', 'scheduler'].map(name =>
    readFileSync(new URL('./node_modules/' + name + '/LICENSE', import.meta.url), 'utf8')
      .replaceAll('\r\n', '\n').trim());
  const notice = [...new Set(licenses)].join('\n\n');
  const output = await build({
    configFile: false, publicDir: false, plugins: [react()], define, logLevel: 'error',
    build: { write: false, lib: { entry: fileURLToPath(new URL('./src/director/index.tsx', import.meta.url)),
      name: 'RehearsalDirector', formats: ['iife'] } },
  });
  const files = (Array.isArray(output) ? output[0] : output).output;
  const js = files.find(f => f.type === 'chunk').code.replace(/<\/script/gi, '<\\/script');
  const css = files.filter(f => f.fileName.endsWith('.css')).map(f => f.source).join('\n');
  return `<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; media-src blob:; connect-src 'none'">
<!-- Third-party software: React, React DOM, Scheduler
${notice}
-->
<title>Rehearsal · 多角色体验台</title><style>${css}</style><div id="root"></div><script>${js}</script></html>`;
}

export default defineConfig({
  plugins: [react(), {
    name: 'portable-director',
    async generateBundle() {
      this.emitFile({ type:'asset', fileName:'director.html', source:await directorPage() });
    },
    configureServer(server) {
      server.middlewares.use('/director.html', async (_, res, next) => {
        try { res.setHeader('Content-Type','text/html;charset=utf-8'); res.end(await directorPage()); }
        catch (error) { next(error); }
      });
    },
  }],
  define: { __PITCH_COUNTS__: define.__PITCH_COUNTS__ },
  server: { proxy: { '/api': { target: 'http://127.0.0.1:8000', ws: true } } },
});
