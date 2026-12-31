import { defineConfig, devices } from "@playwright/test";

const PORT = 8123;
export default defineConfig({
  testDir: "e2e",
  timeout: 45_000,
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  workers: process.env.CI ? 2 : 4,
  reporter: process.env.CI ? [["list"], ["html", { open: "never" }]] : "list",
  use: { baseURL: `http://localhost:${PORT}`, trace: "retain-on-failure", ...devices["Desktop Chrome"], launchOptions: { args: ["--autoplay-policy=no-user-gesture-required"] } },
  webServer: { command: `${process.env.PYTHON ?? "../.venv/bin/python"} ../tests/browser_server.py ${PORT}`, port: PORT, reuseExistingServer: false },
});
