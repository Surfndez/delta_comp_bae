import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { resolve } from 'path';

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [vue()],
  build: {
    sourcemap: true,
    rollupOptions: {
      input: {
        //design: resolve(__dirname, 'design.html'),
        main: resolve(__dirname, 'index.html'),
        //login: resolve(__dirname, 'login.html'),
      },
      output: {
        manualChunks: {
          vue: ["@heroicons/vue/24/outline"]
        }
      }
    },
  },
  resolve: {
    alias: {
      '@': resolve(__dirname, 'src'),
      '#root': resolve(__dirname)
    }
  },
})
