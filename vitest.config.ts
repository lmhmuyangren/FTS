// Vitest 配置：仅收集纯逻辑单元测试（E2E 由 Playwright 单独运行）。
import { defineConfig } from 'vitest/config';

export default defineConfig({
  test: {
    include: ['tests/unit/**/*.test.ts'],
    environment: 'node',
    globals: true,
  },
});
