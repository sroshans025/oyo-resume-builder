
import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
import os from "node:os";
import path from "node:path";

const API = process.env.VITE_API_PROXY ?? "http://127.0.0.1:8000";
const SITE_URL = (process.env.VITE_SITE_URL ?? "").replace(/\/$/, "");

export default defineConfig({
  // Keep the dev-server dependency cache out of the project folder: synced folders (OneDrive, Dropbox) can lock or
  // delete cache files mid-run, which leaves the app blank with "useLocation() may be used only in the context of a Router".
  cacheDir: path.join(os.tmpdir(), "ai-resume-builder-vite"),
  plugins: [
    react(),
    tailwindcss(),
    // Social-preview tags need absolute URLs: set VITE_SITE_URL=https://your-domain when building for production.
    { name: "site-url", transformIndexHtml: (html: string) => html.replaceAll("__SITE_URL__", SITE_URL) },
  ],
  resolve: { alias: { "@": path.resolve(__dirname, "src") } },
  server: {
    port: 5173,
    proxy: { "/api": { target: API, changeOrigin: false } },
  },
  preview: { port: 4173, proxy: { "/api": { target: API, changeOrigin: false } } },
  build: {
    sourcemap: false,
    rollupOptions: {
      output: {
        manualChunks: {
          react: ["react", "react-dom", "react-router-dom"],
          ui: ["@radix-ui/react-dialog", "@radix-ui/react-dropdown-menu", "@radix-ui/react-tooltip", "@radix-ui/react-tabs", "framer-motion"],
          dnd: ["@dnd-kit/core", "@dnd-kit/sortable", "@dnd-kit/utilities"],
        },
      },
    },
  },
  test: {
    environment: "jsdom",
    globals: true,
    setupFiles: ["./src/test/setup.ts"],
    css: false,
  },
});
