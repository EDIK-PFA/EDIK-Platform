import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";

// "npm run dev" forwards /api to the Gateway, as nginx does in Docker.
// The port comes from GATEWAY_PORT in the .env file at the root of the project.
export default defineConfig(({ mode }) => {
  const { GATEWAY_PORT = "8080" } = loadEnv(mode, "..", "GATEWAY_");
  return {
    plugins: [react()],
    server: { port: 5173, strictPort: true, proxy: { "/api": "http://localhost:" + GATEWAY_PORT } },
  };
});
