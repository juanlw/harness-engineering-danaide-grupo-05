import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
import { defineConfig } from "vitest/config";

// Las pruebas de fechas en hora local corren con una zona fija (R6).
process.env.TZ = "America/Argentina/Buenos_Aires";

const apiUrl = process.env.API_URL ?? "http://localhost:8000";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    port: 5173,
    // Solo estos Host: el navegador local y Playwright desde el contenedor "web" (evita DNS rebinding).
    allowedHosts: ["localhost", "web"],
    proxy: {
      "/api": {
        target: apiUrl,
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ""),
      },
    },
  },
  test: {
    environment: "jsdom",
    setupFiles: ["src/setupTests.ts"],
    include: ["src/**/*.test.{ts,tsx}"],
    coverage: {
      provider: "v8",
      include: ["src/**/*.{ts,tsx}"],
      exclude: ["src/main.tsx", "src/setupTests.ts", "src/**/*.test.{ts,tsx}"],
      thresholds: { lines: 80, statements: 80, functions: 80, branches: 80 },
    },
  },
});
