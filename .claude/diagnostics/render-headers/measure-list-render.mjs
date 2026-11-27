// Measures how long a dashboard list (expansion-panel headers) takes to
// render after its list response arrives, under CDP CPU throttling.
//
// Usage (API on :8000 and a built front served somewhere, e.g. :3130):
//   node measure-list-render.mjs --base http://localhost:3130 \
//     --label before --out results-before.json
// Options: --api URL (default http://localhost:8000/api), --colls
//   project,note  --sizes 40,100  --rates 1,4,6  --runs 3
// Playwright is not a dependency of the repo: it is loaded from the npx
// cache; override with PW_DIR=/path/to/node_modules/playwright.
// Credentials are read from docs/keys/local-dashboard-credentials.md and
// never printed.
//
// Per run: fresh context, open /dashboard/{coll}, load 10 rows (warm-up,
// unthrottled), open the page-size menu, throttle, pick {size}. Timeline:
//   t0        responseEnd of the list XHR (Resource Timing)
//   shell     first frame with every row's panel title (may still be the
//             PanelCommon fallback while the {Model}Header import resolves)
//   headers   first frame with every row rendered by HeaderCommon (title,
//             icons: the "essential" part)
//   full      same, and no header still shows "Cargando detalles..."
// "paint" = the next frame's rAF timestamp: by then that frame is on
// screen. (A MessageChannel probe was tried and rejected: under load its
// message queues behind the headers' timers.)
// Long tasks are those overlapping [t0, full_paint]. CDP Performance
// metrics deltas cover click -> all headers full + 500 ms (busy time).

import { createRequire } from 'node:module'
import { readFileSync, writeFileSync } from 'node:fs'
import { execSync } from 'node:child_process'

const require = createRequire(import.meta.url)
const PW_DIR = process.env.PW_DIR
  || '/home/rick/.npm/_npx/705bc6b22212b352/node_modules/playwright'
const { chromium } = require(PW_DIR)

const REPO = '/home/rick/dev/ibero/ocsa'
const CRED_FILE = `${REPO}/docs/keys/local-dashboard-credentials.md`

function arg(name, def) {
  const i = process.argv.indexOf(`--${name}`)
  return i > -1 ? process.argv[i + 1] : def
}
const BASE = arg('base', 'http://localhost:3130')
const API = arg('api', 'http://localhost:8000/api')
const LABEL = arg('label', 'run')
const OUT = arg('out', `results-${LABEL}.json`)
const COLLS = arg('colls', 'project,note').split(',')
const SIZES = arg('sizes', '40,100').split(',').map(Number)
const RATES = arg('rates', '1,4,6').split(',').map(Number)
const RUNS = Number(arg('runs', '3'))

function credentials() {
  const txt = readFileSync(CRED_FILE, 'utf8')
  const user = txt.match(/Usuario:\s*`([^`]+)`/)[1]
  const pass = txt.match(/Contraseña:\s*`([^`]+)`/)[1]
  return { user, pass }
}

async function getToken() {
  const { user, pass } = credentials()
  const res = await fetch(`${API}/login/`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username: user, password: pass }),
  })
  if (!res.ok) throw new Error(`login failed: ${res.status}`)
  return (await res.json()).token
}

// Runs in the page before any app code.
function initScript() {
  window.__lt = []
  new PerformanceObserver(list => {
    for (const e of list.getEntries())
      window.__lt.push({ start: e.startTime, dur: e.duration })
  }).observe({ type: 'longtask', buffered: true })

  // titles: panel title rows (PanelCommon fallback or a real header);
  // headers: rows already rendered by HeaderCommon; placeholders: headers
  // still showing their own "Cargando detalles..." instead of details.
  window.__sample = () => {
    const titles = document.querySelectorAll('.v-expansion-panel-title')
    let headers = 0
    let placeholders = 0
    for (const t of titles) {
      if (!t.querySelector('.v-toolbar-title')) continue
      headers++
      for (const b of t.querySelectorAll('.v-btn'))
        if (b.textContent.includes('Cargando detalles')) placeholders++
    }
    return { titles: titles.length, headers, placeholders }
  }

  // Records one sample per frame until stopped.
  window.__startFrames = () => {
    window.__frames = []
    window.__stopFrames = false
    const tick = ts => {
      if (window.__stopFrames) return
      window.__frames.push({ ts, ...window.__sample() })
      requestAnimationFrame(tick)
    }
    requestAnimationFrame(tick)
  }
}

async function waitRows(page, expected, timeout = 60000) {
  await page.waitForFunction(n => {
    const s = window.__sample()
    return s.titles === n && s.headers === n && s.placeholders === 0
  }, expected, { timeout, polling: 100 })
}

async function openPageSizeMenu(page) {
  const sel = page.locator('.v-select').filter({ hasText: 'results' })
  await sel.locator('.v-field').click()
  await page.getByRole('option').first().waitFor()
}

async function pickOption(page, text) {
  await page.getByRole('option', { name: String(text), exact: true }).click()
}

function median(xs) {
  const v = xs.filter(x => x != null).sort((a, b) => a - b)
  if (!v.length) return null
  const m = Math.floor(v.length / 2)
  return v.length % 2 ? v[m] : (v[m - 1] + v[m]) / 2
}

const metricKeys = ['ScriptDuration', 'TaskDuration', 'LayoutDuration',
  'RecalcStyleDuration']

async function metrics(cdp) {
  const { metrics: m } = await cdp.send('Performance.getMetrics')
  return Object.fromEntries(m.filter(x => metricKeys.includes(x.name))
    .map(x => [x.name, x.value]))
}

async function oneRun(browser, token, coll, size, rate) {
  const ctx = await browser.newContext({
    ignoreHTTPSErrors: true, viewport: { width: 1600, height: 1000 } })
  const host = new URL(BASE).hostname
  await ctx.addCookies([{ name: 'auth_ocsa', value: token, domain: host,
    path: '/' }])
  await ctx.addInitScript(initScript)
  const page = await ctx.newPage()
  const cdp = await ctx.newCDPSession(page)
  await cdp.send('Performance.enable')
  let payload = null
  let payloadBytes = null
  page.on('response', async r => {
    const u = r.url()
    if (u.includes(`/api/${coll}/?`) && u.includes(`page_size=${size}`))
      try {
        const body = await r.body()
        payloadBytes = body.length
        payload = JSON.parse(body.toString())
      } catch { /* cancelled */ }
  })
  // First SSR request after a cold start may 500; retry once.
  let resp = await page.goto(`${BASE}/dashboard/${coll}`)
  if (resp.status() >= 500) resp = await page.goto(`${BASE}/dashboard/${coll}`)
  await page.locator('.v-select').filter({ hasText: 'results' })
    .waitFor({ timeout: 60000 })
  await page.waitForTimeout(1500)

  // Warm-up: 10 rows, unthrottled.
  await openPageSizeMenu(page)
  await pickOption(page, 10)
  await waitRows(page, 10)
  await page.waitForTimeout(800)

  await openPageSizeMenu(page)
  await cdp.send('Emulation.setCPUThrottlingRate', { rate })
  const m0 = await metrics(cdp)
  await page.evaluate(() => window.__startFrames())
  const tClick = await page.evaluate(() => performance.now())
  await pickOption(page, size)
  await page.waitForFunction(() => window.__frames && window.__frames.length,
    null, { timeout: 60000 })
  await page.waitForResponse(r => r.url().includes(`/api/${coll}/?`)
    && r.url().includes(`page_size=${size}`), { timeout: 60000 })
  await page.waitForTimeout(300)
  const expected = payload?.results ? payload.results.length
    : (payload ? payload.length : size)
  await waitRows(page, expected, 120000)
  await page.waitForTimeout(500)
  const m1 = await metrics(cdp)
  const data = await page.evaluate(({ coll, size }) => {
    window.__stopFrames = true
    const res = performance.getEntriesByType('resource').filter(e =>
      e.name.includes(`/api/${coll}/?`) && e.name.includes(`page_size=${size}`))
    const r = res[res.length - 1]
    return { frames: window.__frames, lt: window.__lt,
      t_req_start: r?.startTime, t0: r?.responseEnd,
      transfer: r?.transferSize, encoded: r?.encodedBodySize,
      decoded: r?.decodedBodySize }
  }, { coll, size })
  await cdp.send('Emulation.setCPUThrottlingRate', { rate: 1 })
  await ctx.close()

  if (process.env.DEBUG_FRAMES)
    console.error(JSON.stringify({ t0: data.t0, tClick,
      frames: data.frames.filter(f => f.titles || f.placeholders) }))
  const after = data.frames.filter(f => f.ts >= data.t0)
  const fShell = after.find(f => f.titles === expected)
  const fHead = after.find(f => f.headers === expected)
  const fFull = after.find(f => f.headers === expected
    && f.placeholders === 0)
  const framesWithPh = after.filter(f => f.headers > 0 && f.placeholders > 0)
  // Frame i is on screen by the time frame i+1's rAF fires.
  const shown = f => data.frames[data.frames.indexOf(f) + 1]?.ts ?? f.ts
  const paint = f => f ? +(shown(f) - data.t0).toFixed(1) : null
  const endT = fFull ? shown(fFull) : null
  const lts = data.lt.filter(l => l.start + l.dur > data.t0 && l.start < endT)
  const d = k => m1[k] != null ? +(1000 * (m1[k] - m0[k])).toFixed(1) : null
  return {
    coll, size, rate, rows: expected,
    request_ms: +(data.t0 - data.t_req_start).toFixed(1),
    click_to_response_ms: +(data.t0 - tClick).toFixed(1),
    shell_paint_ms: paint(fShell),
    headers_paint_ms: paint(fHead),
    full_paint_ms: paint(fFull),
    frames_with_placeholders: framesWithPh.length,
    max_placeholders_seen: Math.max(0, ...after.map(f => f.placeholders)),
    longtasks: lts.length,
    longtask_total_ms: +lts.reduce((a, l) => a + l.dur, 0).toFixed(1),
    longest_task_ms: +Math.max(0, ...lts.map(l => l.dur)).toFixed(1),
    script_ms: d('ScriptDuration'), task_ms: d('TaskDuration'),
    layout_ms: d('LayoutDuration'), style_ms: d('RecalcStyleDuration'),
    payload_bytes: payloadBytes,
  }
}

async function main() {
  const token = await getToken()
  const browser = await chromium.launch({ channel: 'chrome', headless: true })
  const runs = []
  for (const coll of COLLS)
    for (const size of SIZES)
      for (const rate of RATES)
        for (let i = 1; i <= RUNS; i++) {
          try {
            const r = { label: LABEL, run: i,
              ...await oneRun(browser, token, coll, size, rate) }
            runs.push(r)
            console.log(JSON.stringify(r))
          } catch (e) {
            console.log(JSON.stringify({ label: LABEL, coll, size, rate,
              run: i, error: String(e).slice(0, 300) }))
            runs.push({ label: LABEL, coll, size, rate, run: i,
              error: String(e) })
          }
        }
  const version = browser.version()
  await browser.close()
  const summary = []
  for (const coll of COLLS)
    for (const size of SIZES)
      for (const rate of RATES) {
        const rs = runs.filter(r => r.coll === coll && r.size === size
          && r.rate === rate && !r.error)
        const keys = ['shell_paint_ms', 'headers_paint_ms', 'full_paint_ms', 'longtask_total_ms',
          'longest_task_ms', 'script_ms', 'task_ms', 'request_ms']
        summary.push({ coll, size, rate, n: rs.length, rows: rs[0]?.rows,
          ...Object.fromEntries(keys.map(k => [k, median(rs.map(r => r[k]))]))
        })
      }
  let cpu = ''
  try {
    cpu = execSync("lscpu | grep 'Model name'").toString().trim()
  } catch { /* not linux */ }
  writeFileSync(OUT, JSON.stringify({ label: LABEL, date: new Date()
    .toISOString(), chrome: version, cpu, base: BASE, runs, summary },
  null, 2))
  console.table(summary)
}

main().catch(e => { console.error(e); process.exit(1) })
