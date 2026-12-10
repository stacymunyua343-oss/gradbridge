import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import path from "path";

export default defineConfig({
  plugins: [react()],
  define: {
    "process.env.NODE_ENV": JSON.stringify("production"),
  },
  build: {
    outDir: path.resolve(__dirname, "../studentsphere/static/js"),
    emptyOutDir: false,
    lib: {
      entry: path.resolve(__dirname, "src/main.jsx"),
      name: "GradBridgeUI",
      formats: ["iife"],
      fileName: () => "gradbridge-react.js",
    },
    rollupOptions: {
      output: {
        inlineDynamicImports: true,
      },
    },
  },
});
