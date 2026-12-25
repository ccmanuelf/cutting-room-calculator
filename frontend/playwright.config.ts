import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { defineConfig } from '@playwright/test'
import { readPorts } from './ports.js'

const ports = readPorts()
const backend = `http://127.0.0.1:${ports.backend}`
// The public demo (CRC_DEMO=1, SPEC AC36) runs as a second backend, on the port after BACKEND_PORT (or the one after
// that, should FRONTEND_PORT sit there), for demo.spec.ts alone.
const demoPort = ports.backend + 1 === ports.frontend ? ports.backend + 2 : ports.backend + 1
const demoBackend = `http://127.0.0.1:${demoPort}`
// Neither server takes the demo from the shell: the first is pinned off, the second on.
const shell = { ...process.env, CRC_ALLOWED_HOSTS: '' }

export default defineConfig({
  testDir: 'tests/e2e',
  reporter: 'list',
  use: {
    baseURL: backend,
    viewport: { width: 1280, height: 800 },
  },
  projects: [
    { name: 'app', testIgnore: /demo\.spec\.ts$/ },
    { name: 'demo', testMatch: /demo\.spec\.ts$/, use: { baseURL: demoBackend } },
  ],
  // Playwright starts these in order, each once the one before answers, so the second serves the build the first made.
  webServer: [
    {
      // The real backend serving the real build, started the way the README starts it. It needs backend/.venv: see the
      // README.
      command: 'npm run build && npm run backend',
      url: `${backend}/api/health`,
      // An empty database of its own, so a run never touches the one in backend/data and always starts in solo mode.
      env: { ...shell, CRC_DEMO: '0', CRC_DB_PATH: join(tmpdir(), `crc-e2e-${process.pid}.sqlite`) } as Record<string, string>,
      reuseExistingServer: false,
      timeout: 120_000,
    },
    {
      command: 'npm run backend',
      url: `${demoBackend}/api/health`,
      env: {
        ...shell,
        CRC_DEMO: '1',
        BACKEND_PORT: String(demoPort),
        CRC_DB_PATH: join(tmpdir(), `crc-e2e-demo-${process.pid}.sqlite`),
      } as Record<string, string>,
      reuseExistingServer: false,
      timeout: 60_000,
    },
  ],
})
