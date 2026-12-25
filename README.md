# Cutting room calculator

Turns a cutting order into a lay plan and then into the time, materials and capacity of a cutting room: cutting hours
and shifts as you type, spreads and plies per lay, a marker request list (several sizes can share one marker), fabric
and marker yards, rolls, minutes by activity, pieces and plies per week and per hour, and, for the people allowed to
see them, cost per order and per piece. Every number has its math one click away: a named formula with this order's
numbers in it. It is for BOM usage and capacity planning,
with good default values that the people who set them can change.

- **The spec** is `SPEC.md`, with the known answers the tests check; the decisions behind it are in `docs/SETTLED.md`.
- **The User Guide** is inside the app, written for the PowerUser and the Admin. Each worked example has a Try it
  button, and every one of them is a test.
- **Who sees what.** Run alone, there is no sign-in and the one person is Admin. In team mode the roles are Reader,
  Creator, PowerUser and Admin; only PowerUser and Admin see or change rates and costs, and everyday roles run plans with
  them as hidden defaults. Each settings change is a new version with who and when, and every run is kept.
- **Defaults** ship as placeholders in `backend/seed/settings.json`. Weekly hours default to the Mexico legal maximum
  for the plan year (46 in 2027, 44 in 2028, 42 in 2029, 40 from 2030), and a PowerUser can lower them.
- **Exports**: a PDF report (a cover of one-line answers that link to stand-alone sections, then an appendix of full
  tables), an XLSX workbook with the same structure in which every figure is a formula on its Inputs sheet (change an
  input and every sheet follows; only the flags and warnings stay as the run found them), CSV tables, and the JSON
  hand-off file another
  app can read (Calculator conventions note v1.3, `docs/CONVENTIONS.md`). `examples/handoff.json`
  is one, made by running the guide's worked example; it never carries a rate or a cost.
- **Nothing leaves your machine**, as far as the backend's routes, the page's calls and the dependencies show. The
  backend listens on 127.0.0.1 only (the public demo's start command binds 0.0.0.0 behind the host's proxy: README ›
  *Public demo*), and the data stays in one SQLite file, `backend/data/` by default or the path in
  `CRC_DB_PATH`.

## Install

You need Node.js, at a version `frontend/package.json` allows, and uv 0.13.5.

```sh
cd backend
uv venv .venv
uv pip install --python .venv/bin/python -r requirements-dev.txt

cd ../frontend
npm ci
npm run test:browser-install
```

`uv venv` uses the Python version in `backend/.python-version`, and downloads it if needed. The browser for the tests
goes inside `frontend/node_modules`. To run the app without its tests, `backend/requirements.txt` is enough.

## Run

The built page and the API together, on 127.0.0.1 at the backend's port (see *Ports*):

```sh
cd frontend
npm run build
npm run backend
```

The backend serves the built page, so it stops at startup if `frontend/dist` isn't there.

While working on the page, keep that backend running and start the page in a second terminal, then open the address it
prints. Requests to `/api` go to the backend.

```sh
cd frontend
npm run dev
```

## Ports

The backend listens on 8713 and the page on 5713. The backend and the page each use a port, `BACKEND_PORT` and `FRONTEND_PORT`, with their defaults in `.env.example`.
To change them on your machine, copy `.env.example` to `.env` here, at the repository's root (not in `frontend/` or
`backend/`), and edit it. `.env` is not committed. A variable set in your shell wins over `.env`, for one run:
`BACKEND_PORT=8811 npm run test:e2e`.

`frontend/ports.js` reads them, and the backend (`npm run backend`), the page (`npm run dev`) and the browser tests take
them from there. `npm run dev` stops if its port is taken, instead of moving to another one.

## Public demo

One environment switch turns the app into a public demo for a hosted web service, where no shared setting or site
profile is saved, a visitor's own runs last only as long as the host's disk, and nobody can lock the app (SPEC AC36). It
is off unless set:

- `CRC_DEMO=1`: each browser is its own anonymous visitor, a PowerUser with no sign-in, who sees only its own saved
  results and last inputs; sign-in, accounts, the solo/team switch and every shared save (settings, site profiles)
  answer 403, and a value changes for one run only. Every screen says it is the public demo.
- `CRC_ALLOWED_HOSTS`: the host names the demo answers besides 127.0.0.1, localhost and [::1], comma separated (the
  service's own address, for example `cutting-room-calculator.onrender.com`). It is read only with `CRC_DEMO=1`.
- `CRC_DB_PATH`: where the store goes, as always (by default `backend/data/`).

On Render, as a web service with the native Python runtime:

```sh
# Build command
cd frontend && npm ci && npm run build && cd ../backend && pip install -r requirements.txt
# Start command
cd backend && python -m uvicorn --factory app.main:create_app --host 0.0.0.0 --port $PORT --forwarded-allow-ips '*'
```

Environment: `CRC_DEMO=1`, `CRC_ALLOWED_HOSTS` set to the service's address, `PYTHON_VERSION=3.13.17` and
`NODE_VERSION=22.22.2`. A free web service sleeps when idle and loses its disk when it sleeps, restarts or redeploys,
so what visitors type is gone then.

## Test

```sh
cd backend
.venv/bin/python -m pytest

cd ../frontend
npm run typecheck
npm test
npm run test:e2e
```

`npm run typecheck` checks the types of the page, its tests and its configs, `.vue` files included; the build and the
tests don't.

The backend tests include the spec's known answers (`backend/tests/known_answers.py`) and the guide's worked examples
(`backend/tests/test_guide.py`), which read each example's inputs and numbers from the guide's own text, in English and
Spanish, and run them through the app.

`npm run test:e2e` first installs the test browser into `frontend/node_modules` if it is not there yet (the same step as
`npm run test:browser-install`), then builds the page, starts the real backend with `npm run backend` and drives the page in a browser. It
needs `backend/.venv` from the install step, and the backend's port free: if anything is listening there, the run stops
instead of testing an old build. Stop your own backend first. The browser tests use a database file in the system's temporary folder, so they never
touch your saved results.

## Adding or changing a dependency

`DOCS-SOURCES.md` lists every direct dependency with the version it was checked at and its official docs, and says how
to check an API against what is installed. A change that adds a dependency, removes one or moves one to a new major
version (a new minor one, for 0.x) updates its row in the same change: `npm test` fails until it does
(`frontend/tests/unit/docs-sources.test.ts`).

## Updating the Python pins

`backend/requirements.txt` and `backend/requirements-dev.txt` are generated from the two `.in` files, and pin every
package in the tree. They were generated with uv 0.13.5. The cutoff makes the tool enforce the two-week rule: it can't
see a release younger than two weeks.

```sh
cd backend
# On Linux: CUTOFF="$(date -u -d '14 days ago' +%Y-%m-%dT%H:%M:%SZ)"
CUTOFF="$(date -u -v-14d +%Y-%m-%dT%H:%M:%SZ)"
uv pip compile requirements.in --python-version 3.13 --exclude-newer "$CUTOFF" -o requirements.txt
uv pip compile requirements-dev.in --python-version 3.13 --exclude-newer "$CUTOFF" -o requirements-dev.txt
```

A rerun keeps the current pins and updates the cutoff in the file's header. Add `--upgrade` to both commands to move to
the newest allowed releases. If a version named in an `.in` file is too new, the command stops with an error: that is
the rule working.

## Credits

- Fonts: Archivo and Source Sans 3, SIL Open Font License 1.1. The page loads them from `@fontsource`; the PDF report
  embeds them from `backend/app/fonts/`, beside their licence files (`Archivo-OFL.txt`, `SourceSans3-OFL.txt`).
- Icons: Tabler Icons, MIT License. The page draws them from `@tabler/icons-vue`; the PDF report draws them from
  `backend/app/icons/tabler.json`, beside `Tabler-LICENSE.txt`.

## Licence

MIT, copyright Manuel Campos. See `LICENSE`.
