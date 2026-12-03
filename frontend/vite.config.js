import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    // sin changeOrigin: el Host sigue siendo el de la web y la API acepta sus peticiones (ver same_origin)
    proxy: { '/api': { target: 'http://localhost:8000', changeOrigin: false } },
    // copia dañada por OneDrive que Windows no deja borrar: el vigilante de Vite no debe entrar
    watch: { ignored: ['**/node_modules_roto/**'] },
  },
  test: { environment: 'jsdom', setupFiles: './src/test-setup.js', globals: true },
})
