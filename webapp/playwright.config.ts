// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later
import { defineConfig } from '@playwright/test';

// Uses the installed Google Chrome with a fresh, empty profile for every test.
export default defineConfig({
  testDir: 'tests/e2e',
  timeout: 20_000,
  expect: { timeout: 4_000 },
  use: { baseURL: 'http://localhost:4174', channel: 'chrome', viewport: { width: 1440, height: 980 }, locale: 'de-DE', timezoneId: 'Europe/Berlin' },
  webServer: { command: 'npx vite preview --port 4174 --strictPort', url: 'http://localhost:4174', reuseExistingServer: false },
});
