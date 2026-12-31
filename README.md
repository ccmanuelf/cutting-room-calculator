# Cutting room calculator

[English](#cutting-room-calculator) · [Español](#español)

**How long will this order take to cut?** A cutting room supervisor or line leader asks it when an order lands, and
this calculator answers from what the floor reads on the order (the marker, the pieces per color, the due date): cutting
hours and shifts, spreads and plies, the fabric to pull and its rolls, and whether it fits before it is due. Behind it
sits a full planner for the planners, engineers and costing staff who set it up. It is generic, for any shop that cuts
fabric, and lists no products, styles or fabrics: you type what you are cutting.

## Try it online

The public demo is live at https://cutting-room-calculator.onrender.com. It opens on a sample
order, so you see an answer before you type anything; the first open after a quiet spell can take about a minute while
the free host wakes up ([Render's free-tier docs](https://render.com/docs/free)). Each browser sees only its own runs,
and settings change for your own run only. Two lines at the top of every screen read "Public demo: nothing is kept.
Run and export as many times as you like." and "What you type goes to this demo's server; other visitors don't see
it." What is kept, and where: your runs and last inputs stay on the demo's server, unseen by other visitors, until the
free host's disk is wiped, which happens when it sleeps, restarts or redeploys; the last order on the first screen also
stays in your own browser's storage on your computer, so a return visit opens on it. The demo keeps up to your last 50
runs, and plans orders up to its own limits (*Public demo*, below).

![The "Quick answer" screen of the public demo, with its sample order](docs/screenshots/demo-quick-answer-en.png)

## What you get

- **The quick answer.** The first screen asks one question and answers it: cutting hours first, then shifts, spreads ×
  plies, fabric yards and rolls, and the pieces to cut against the order.
- **The full planner, one tap away.** *Open the full planner* takes the same order to *Plan an order*: lay plan by fabric
  and color, a marker request list (several sizes can share one marker), crews, plotters and tables, minutes by
  activity, capacity per week and per hour, and an estimate mode for orders with no marker yet, which plans the ply
  heights of every size together so an order can need fewer spreads.
- **Exports.** A PDF report, an Excel workbook whose figures are live formulas, CSV tables, and a JSON hand-off file
  another app can read.
- **English and Spanish**, on the page and in the exports, with yards and inches or meters and centimeters.
- **Solo or team.** Used alone there is no sign-in; a team signs in with roles (Reader, Creator, PowerUser, Admin), and
  of those roles only PowerUser and Admin see or change rates and costs.

## How it works

- **Results show their math**: *See the math* gives every number as a named formula, every group in parentheses, then
  with this order's numbers. **Every value shows its source** (default, estimated, legal maximum, entered or before this
  setting).
- **Built on published methods**, checked against published studies and long floor experience. The in-app User Guide
  explains each method, and every worked example in it is also a test.
- **Defaults are a starting point**, not "the right" values: each shop tunes them to its own tables, crews and times.
  The figures are fair, directionally correct estimates for planning and quoting, not a costing system of record.

## For developers

### Project files

- **The spec** is `SPEC.md`, with the known answers the tests check; the decisions behind it are in `docs/SETTLED.md`.
- **The User Guide** is inside the app (`frontend/src/guide/`), in English and Spanish. Each worked example in the full
  planner's sections has a Try it button, and every worked example in the guide is a test.
- **Defaults** ship as placeholders in `backend/seed/settings.json`. Weekly hours default to the Mexico legal maximum
  for the plan year (46 in 2027, 44 in 2028, 42 in 2029, 40 from 2030), and a PowerUser can lower them.

### Who sees what, and where data is kept

Run alone, there is no sign-in and the one person is Admin. In team mode the roles are Reader, Creator, PowerUser and
Admin; only PowerUser and Admin see or change rates and costs, and everyday roles run plans with them as hidden
defaults. Each settings change is a new version with who and when, and every run is kept.

Nothing leaves your machine, as far as the backend's routes, the page's calls and the dependencies show. The backend
listens on 127.0.0.1 only (the public demo's start command binds 0.0.0.0 behind the host's proxy: *Public demo*,
below), and the data stays in one SQLite file, `backend/data/` by default or the path in `CRC_DB_PATH`.

### Exports and the hand-off file

A PDF report (a cover of one-line answers that link to stand-alone sections, then an appendix of full tables), an XLSX
workbook with the same structure in which every figure is a formula on its Inputs sheet (change an input and every sheet
follows; only the flags and warnings stay as the run found them), CSV tables, and the JSON hand-off file another app can
read (Calculator conventions note v1.4, `docs/CONVENTIONS.md`). `examples/handoff.json` is one, made by running the
guide's worked example; it never carries a rate or a cost.

Since format version 2 the file also carries the capacity answer the page shows, copied from the saved result with no
new arithmetic, so a core app such as ALB-SAM can compare its own plan with it:

```json
"capacity": {
  "pieces_per_week": 48846.25547682986,
  "plies_per_week": 814.1042579471643,
  "pieces_per_hour": 1061.8751190615187,
  "hours_per_week": 46.0,
  "limited_by": "crew",
  "efficiency_percent": 80
}
```

Pieces and plies a week are at the order's own mix; pieces an hour are per hour of the working week; `hours_per_week`
is the hours a week the answer used; `limited_by` names the resource that sets the pace (`crew`, `support`, `plotters`
or `tables`, the cutting crew, the support crew, the plotters or the tables); `efficiency_percent` is the planned
efficiency setting the run used. Once a core app reads the file, the core app's answer takes precedence: with
variables of its own it may give a different answer, and that does not make this calculator wrong. The calculator is
an optional add-on; a core app runs without it.

### Install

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

### Run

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

### Ports

The backend listens on 8713 and the page on 5713. The backend and the page each use a port, `BACKEND_PORT` and
`FRONTEND_PORT`, with their defaults in `.env.example`. To change them on your machine, copy `.env.example` to `.env`
here, at the repository's root (not in `frontend/` or `backend/`), and edit it. `.env` is not committed. A variable set
in your shell wins over `.env`, for one run: `BACKEND_PORT=8811 npm run test:e2e`.

`frontend/ports.js` reads them, and the backend (`npm run backend`), the page (`npm run dev`) and the browser tests take
them from there. `npm run dev` stops if its port is taken, instead of moving to another one.

### Test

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
`npm run test:browser-install`), then builds the page, starts the real backend with `npm run backend` and drives the
page in a browser. It needs `backend/.venv` from the install step, and the backend's port free: if anything is
listening there, the run stops instead of testing an old build. Stop your own backend first. The browser tests use a
database file in the system's temporary folder, so they never touch your saved results.

### Public demo

One environment switch turns the app into a public demo for a hosted web service, where no shared setting or site
profile is saved, a visitor's own runs last only as long as the host's disk, and nobody can lock the app (SPEC AC36). It
is off unless set:

- `CRC_DEMO=1`: each browser is its own anonymous visitor, a PowerUser with no sign-in, who sees only its own saved
  results and last inputs; sign-in, accounts, the solo/team switch and every shared save (settings, site profiles)
  answer 403, and a value changes for one run only. Every screen says it is the public demo, and that what you type
  goes to the demo's server.
- Limits with `CRC_DEMO=1`: 60 runs, lists and exports a minute per client, and 300 live previews a minute on a budget
  of their own; two plan searches or PDF or XLSX exports at once; orders up to 2,000 spreads (and a bounded lay-plan
  search); estimate mode shows the quick plan only, without the joint ply-height search, and says that the search runs
  on your own computer (the owner's pick, Dec 25); the demo keeps up to your last 50 runs, 5,000 in all. Past a limit the demo says so. In every mode a request
  body is at most 512 KB.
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

### Adding or changing a dependency

`DOCS-SOURCES.md` lists every direct dependency with the version it was checked at and its official docs, and says how
to check an API against what is installed. A change that adds a dependency, removes one or moves one to a new major
version (a new minor one, for 0.x) updates its row in the same change: `npm test` fails until it does
(`frontend/tests/unit/docs-sources.test.ts`).

### Updating the Python pins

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

### Credits

- Fonts: Archivo and Source Sans 3, SIL Open Font License 1.1. The page loads them from `@fontsource`; the PDF report
  embeds them from `backend/app/fonts/`, beside their licence files (`Archivo-OFL.txt`, `SourceSans3-OFL.txt`).
- Icons: Tabler Icons, MIT License. The page draws them from `@tabler/icons-vue`; the PDF report draws them from
  `backend/app/icons/tabler.json`, beside `Tabler-LICENSE.txt`.
- Solver: HiGHS, MIT License, through `highspy` (`backend/requirements.in`), for the joint ply-height search in
  estimate mode. It runs on this computer, inside the backend process; the search code (`backend/app/engine/joint.py`)
  opens no network connection.

## Licence and author

MIT licence, copyright Manuel Campos: see [LICENSE](LICENSE). Author: Manuel Campos.

## Español

**¿Cuánto se tarda en cortar esta orden?** La pregunta la hace un supervisor o líder de línea de la sala de corte cuando
llega una orden, y esta calculadora la responde con lo que el piso lee en la orden (el trazo, las piezas por color, la
fecha de entrega): horas de corte y turnos, tendidos y capas, la tela que hay que surtir con sus rollos, y si cabe antes
de su fecha. Detrás hay un planeador completo para quienes la preparan (planeación, ingeniería y costos). Es genérica,
para cualquier taller que corte tela, y no trae listas de productos, estilos ni telas: usted escribe lo que va a cortar.

### Pruébela en línea

La demostración pública está en línea en https://cutting-room-calculator.onrender.com. Abre con una
orden de muestra, así que verá una respuesta antes de escribir nada; la primera vez que se abra después de un rato sin
uso puede tardar cerca de un minuto, mientras el servidor gratuito despierta
([documentación del plan gratuito de Render](https://render.com/docs/free)). Cada navegador ve solo sus propios
cálculos, y la configuración cambia solo para su propio cálculo. Dos líneas arriba de cada pantalla dicen "Demostración
pública: no se guarda nada. Calcule y exporte cuantas veces quiera." y "Lo que escriba se envía al servidor de esta
demostración; otros visitantes no lo ven." Qué se guarda, y dónde: sus cálculos y sus últimos datos quedan en el
servidor de la demostración, sin que otros visitantes los vean, hasta que se borra el disco del servidor gratuito, lo
que ocurre cuando se duerme, se reinicia o se vuelve a desplegar; la última orden de la primera pantalla también queda
en el almacenamiento de su propio navegador, en su computadora, para que al volver se abra con ella. Límites de la
demostración: por cliente, 60 cálculos, listas y exportaciones por minuto, y 300 vistas previas por minuto, con su propio
límite; dos búsquedas de plan o exportaciones a PDF o XLSX a la vez; órdenes de hasta 2,000 tendidos (y una búsqueda de
plan de tendidos acotada); la demostración guarda hasta sus últimos 50 cálculos, 5,000 en total. Al pasar un límite, se
lo dice. En cualquier modo, una solicitud es de 512 KB como máximo.

![La pantalla "Respuesta rápida" de la demostración pública, con su orden de muestra](docs/screenshots/demo-quick-answer-es.png)

### Qué incluye

- **La respuesta rápida.** La primera pantalla hace una pregunta y la responde: primero las horas de corte, luego los
  turnos, tendidos × capas, las yardas de tela y los rollos, y las piezas a cortar contra la orden.
- **El planeador completo, a un toque.** *Abrir el planeador completo* lleva la misma orden a *Planear una orden*: el
  plan de tendidos por tela y color, una lista de trazos para pedir (varias tallas pueden compartir un trazo),
  cuadrillas, plotters y mesas, minutos por actividad, capacidad por semana y por hora, y un modo de estimación para
  órdenes que aún no tienen trazo, que planea juntas las alturas de capas de todas las tallas para que una orden pueda
  necesitar menos tendidos.
- **Exportaciones.** Un reporte PDF, un libro de Excel cuyas cifras son fórmulas vivas, tablas CSV y un archivo de
  entrega JSON que otra aplicación puede leer.
- **Inglés y español**, en la página y en las exportaciones, con yardas y pulgadas o metros y centímetros.
- **Una persona o un equipo.** Usada por una persona no pide inicio de sesión; un equipo entra con roles (Lector,
  Creador, Usuario avanzado, Administrador), y de esos roles solo el Usuario avanzado y el Administrador ven o cambian
  tarifas y costos.

### Cómo funciona

- **Los resultados muestran su cálculo**: *Ver el cálculo* da cada número como una fórmula con nombre, cada grupo entre
  paréntesis, y luego con los números de esta orden. **Cada valor muestra su origen** (predeterminado, estimado, máximo
  legal, capturado o antes de este ajuste).
- **Basada en métodos publicados**, comparados con estudios publicados y con una larga experiencia en piso. La Guía de
  usuario dentro de la aplicación explica cada método, y cada ejemplo resuelto en ella también es una prueba.
- **Los valores predeterminados son un punto de partida**, no "los valores correctos": cada taller los ajusta a sus
  mesas, sus cuadrillas y sus tiempos. Las cifras son estimaciones razonables y en la dirección correcta, para planear
  y cotizar, no un sistema oficial de costos.

### Para desarrolladores

Los pasos para instalar, ejecutar y probar están en inglés, con sus comandos exactos: [Install](#install),
[Run](#run), [Ports](#ports) y [Test](#test). Necesita Node.js y uv 0.13.5; el backend escucha en el puerto 8713 y la
página en el 5713. Los datos quedan en un archivo SQLite (`backend/data/`, o la ruta en `CRC_DB_PATH`), y fuera de la
demostración pública el backend escucha solo en 127.0.0.1. Para montar la demostración pública en Render, vea
[Public demo](#public-demo). La especificación está en `SPEC.md` y las decisiones detrás de ella en `docs/SETTLED.md`.

El archivo de entrega JSON (nota de convenciones de las calculadoras v1.4, `docs/CONVENTIONS.md`; un ejemplo en
`examples/handoff.json`) lleva, desde su formato 2, la respuesta de capacidad que muestra la página, copiada del
resultado guardado sin cálculo nuevo, para que una aplicación central como ALB-SAM compare su propio plan con ella:
piezas y capas por semana con la mezcla de la orden (`pieces_per_week`, `plies_per_week`), piezas por hora de la
semana de trabajo (`pieces_per_hour`), las horas por semana usadas (`hours_per_week`), el recurso que marca el paso
(`limited_by`: `crew`, `support`, `plotters` o `tables`, la cuadrilla de corte, la de apoyo, los plotters o las mesas) y
la eficiencia planeada que usó el cálculo (`efficiency_percent`). Nunca lleva tarifas ni costos. Cuando una aplicación
central lee el archivo, su respuesta tiene prioridad: con variables propias puede dar otro resultado, y eso no hace
que esta calculadora esté mal. La calculadora es un complemento opcional; la aplicación central funciona sin ella.

### Licencia y autor

MIT, copyright Manuel Campos. Vea [LICENSE](LICENSE). Autor: Manuel Campos.
