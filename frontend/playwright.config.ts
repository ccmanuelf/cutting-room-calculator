import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { defineConfig } from '@playwright/test'
import { readPorts } from './ports.js'

const backend = `http://127.0.0.1:${readPorts().backend}`

export default defineConfig({
  testDir: 'tests/e2e',
  reporter: 'list',
  use: {
    baseURL: backend,
    viewport: { width: 1280, height: 800 },
  },
  webServer: {
    // The real backend serving the real build, started the way the README starts it. It needs backend/.venv: see the
    // README.
    command: 'npm run build && npm run backend',
    url: `${backend}/api/health`,
    // An empty database of its own, so a run never touches the one in backend/data and always starts in solo mode.
    env: { ...process.env, CRC_DB_PATH: join(tmpdir(), `crc-e2e-${process.pid}.sqlite`) } as Record<string, string>,
    reuseExistingServer: false,
    timeout: 120_000,
  },
})
