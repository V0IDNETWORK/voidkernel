import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  base: './',
  plugins: [react()],
  build: {
    // The 3D engine is an intentionally separate lazy-loaded chunk (~130 KiB gzip).
    chunkSizeWarningLimit: 600,
    target: 'es2022',
    rollupOptions: {
      output: {
        manualChunks(id) {
          if (id.includes('/three/')) return 'three';
        },
      },
    },
  },
});
