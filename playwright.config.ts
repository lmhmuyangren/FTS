// Playwright 配置：Electron 端到端冒烟测试。
import { defineConfig } from '@playwright/test';

export default defineConfig({
  testDir: './tests/e2e',
  timeout: 60_000,
  retries: 0,
  reporter: 'list',
  use: { headless: false },
});
