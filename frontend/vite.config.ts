import { defineConfig } from 'vite'
import pkg from './package.json'
import vue from '@vitejs/plugin-vue'
import AutoImport from 'unplugin-auto-import/vite'
import Components from 'unplugin-vue-components/vite'
import { ElementPlusResolver } from 'unplugin-vue-components/resolvers'
const buildBase = ((globalThis as any).process?.env?.VITE_BASE_PATH as string | undefined) || '/'

export default defineConfig({
  // 默认根路径；云端走宿主 /atelier/ 反代时用 VITE_BASE_PATH=/atelier/ 构建。
  base: buildBase,
  plugins: [
    vue(),
    AutoImport({ resolvers: [ElementPlusResolver()] }),
    Components({ resolvers: [ElementPlusResolver()] }),
  ],
  server: {
    // 5174 固定；5173 归 L-Port，5175 归 SuliFamily
    host: '0.0.0.0',
    port: 5174,
    strictPort: true,
    proxy: { '/api': 'http://127.0.0.1:5001' },
  },
  preview: {
    port: 5174,
    strictPort: true,
  },
  define: { __APP_VERSION__: JSON.stringify(pkg.version) },
  build: { rollupOptions: { output: { manualChunks: { vendor: ['vue', 'vue-router', 'pinia', 'axios'] } } } },
})
