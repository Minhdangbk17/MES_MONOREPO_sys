import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import path from 'path' // Thêm module path để xử lý đường dẫn

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      // Định nghĩa ký hiệu @ tương đương với thư mục /src
      '@': path.resolve(__dirname, './src'),
    },
  },
})