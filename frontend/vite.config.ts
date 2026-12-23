import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// 开发模式:/api 代理到本地 FastAPI;生产模式由 Nginx 容器反代
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true,
      },
    },
  },
});
