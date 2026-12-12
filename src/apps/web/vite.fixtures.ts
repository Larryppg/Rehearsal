import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import { fileURLToPath } from 'node:url';

const directory = (name: string) => fileURLToPath(new URL(name, import.meta.url));
export default defineConfig({
  root: directory('./standalone/'),
  plugins: [react()],
  publicDir: false,
  server: { fs: { allow: [directory('./'), directory('../../tests/fixtures/')] } },
});
