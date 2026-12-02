import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import { fileURLToPath, URL } from 'node:url';

export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url)),
    },
  },
  server: {
    host: 'localhost',
    port: 5173,
    // Falla si 5173 está ocupado en lugar de saltar a otro puerto,
    // así el origen siempre coincide con el CORS del backend.
    strictPort: true,
  },
});
