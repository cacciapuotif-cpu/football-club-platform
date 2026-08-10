import { defineConfig, devices } from '@playwright/test'

const PORT = process.env.PORT ?? '3000'
const EXTERNAL_BASE_URL = process.env.PLAYWRIGHT_BASE_URL?.trim()
const BASE_URL = EXTERNAL_BASE_URL || `http://127.0.0.1:${PORT}`

export default defineConfig({
  testDir: './tests/e2e',
  timeout: 60_000,
  expect: {
    timeout: 10_000,
  },
  fullyParallel: true,
  use: {
    baseURL: BASE_URL,
    headless: true,
    trace: 'on', // Always trace for ml-predictive tests
  },
  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'] },
    },
  ],
  webServer: EXTERNAL_BASE_URL
    ? undefined
    : {
        command: `npm run dev -- --port ${PORT}`,
        url: BASE_URL,
        reuseExistingServer: !process.env.CI,
        timeout: 120_000,
      },
})
