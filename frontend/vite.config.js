import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

const BACKEND = 'http://127.0.0.1:8000'
// Dirección pública del servidor en Render. Solo se usa al compilar en Vercel, que define VERCEL=1.
const RENDER = 'https://corpus-i8ir.onrender.com'
if (process.env.VERCEL && !RENDER) throw new Error('Falta la dirección de Render en frontend/vite.config.js (RENDER)')

export default defineConfig({
  plugins: [react()],
  define: { __SERVIDOR__: JSON.stringify(process.env.VERCEL ? RENDER.replace(/\/+$/, '') : '') },
  server: {
    port: 5173,
    proxy: {
      '/api': BACKEND,
      '/ws': { target: BACKEND.replace('http', 'ws'), ws: true },
    },
  },
  build: {
    target: 'es2020',
    chunkSizeWarningLimit: 1200,
    assetsInlineLimit: 0, // el modelo .glb y las imágenes van como archivos aparte (cacheables), nunca incrustados
    rolldownOptions: {
      output: {
        // librerías grandes en paquetes propios: cambian poco, así el navegador las guarda en caché entre versiones,
        // y la intro no carga nada que solo use la demo
        codeSplitting: {
          groups: [
            { name: 'react', test: /node_modules[\\/](react|react-dom|scheduler|zustand)[\\/]/, priority: 30 },
            { name: 'iconos', test: /node_modules[\\/]lucide-react/, priority: 20 },
            { name: 'three', test: /node_modules[\\/]three[\\/]/, priority: 15 },
            { name: 'r3f', test: /node_modules[\\/](@react-three|three-stdlib|troika|maath|camera-controls|@monogrid|three-mesh-bvh|stats|suspend-react|its-fine)/, priority: 10 },
          ],
        },
      },
    },
  },
})
