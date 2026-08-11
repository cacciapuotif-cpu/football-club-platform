import { chromium } from 'playwright'

const configuredBaseUrl = process.env.PLAYWRIGHT_BASE_URL
const baseUrl = configuredBaseUrl?.replace('127.0.0.1', 'localhost')
const accessToken = process.env.NEXTGOAL_SMOKE_ACCESS_TOKEN
const playerId = process.env.NEXTGOAL_SMOKE_PLAYER_ID

if (!baseUrl || !accessToken || !playerId) {
  throw new Error(
    'PLAYWRIGHT_BASE_URL, NEXTGOAL_SMOKE_ACCESS_TOKEN and NEXTGOAL_SMOKE_PLAYER_ID are required',
  )
}

const directionLabels = {
  below: 'Sotto il suo normale',
  within: 'Entro il suo normale',
  above: 'Sopra il suo normale',
}

const isWellnessSurfaceMetric = (metric) =>
  metric.code === 'wellness_index' ||
  metric.code === 'srpe_load' ||
  !new Set(['sprint_distance', 'acwr_ewma']).has(metric.code)

const browser = await chromium.launch({ headless: true })

try {
  const context = await browser.newContext()
  const page = await context.newPage()
  const apiUrl = new URL(baseUrl)
  apiUrl.port = '8000'
  apiUrl.pathname = '/api/v1/'

  await page.addInitScript(() => {
    window.localStorage.setItem('nextgoal_refresh_token', 'read-only-live-smoke')
  })
  await page.route('**/api/v1/**', (route) => {
    const url = new URL(route.request().url())
    if (url.pathname.endsWith('/auth/refresh')) {
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          access_token: accessToken,
          refresh_token: 'read-only-live-smoke',
          token_type: 'bearer',
          user_id: 'read-only-live-smoke',
          role: 'coach',
        }),
      })
    }
    if (url.pathname.endsWith('/wellness') && !url.searchParams.has('player_id')) {
      url.searchParams.set('player_id', playerId)
      url.searchParams.set('limit', '500')
    }
    return route.continue({
      url: url.toString(),
      headers: {
        ...route.request().headers(),
        authorization: `Bearer ${accessToken}`,
      },
    })
  })

  const authHeaders = { Authorization: `Bearer ${accessToken}` }
  const historyResponse = await context.request.get(
    `${apiUrl}wellness?player_id=${playerId}&limit=500`,
    { headers: authHeaders, timeout: 180_000 },
  )
  if (!historyResponse.ok()) {
    throw new Error(`live athlete history returned HTTP ${historyResponse.status()}`)
  }
  const history = await historyResponse.json()
  if (!Array.isArray(history) || history.length === 0) {
    throw new Error('live Wellness response contains no real entries')
  }
  const athleteMetrics = history.flatMap((entry) =>
    (Array.isArray(entry.metrics) ? entry.metrics : [])
      .filter(isWellnessSurfaceMetric)
      .map((metric) => ({ metric, entry })),
  )
  const ready = athleteMetrics.find(
    ({ metric }) =>
      metric.current !== null &&
      metric.baseline_ready === true &&
      directionLabels[metric.vs_normal],
  )
  const cold = athleteMetrics.find(
    ({ metric }) => metric.current !== null && metric.baseline_ready === false,
  )
  const noData = athleteMetrics.find(({ metric }) => metric.current === null)

  await page.goto(`${baseUrl}/wellness`, {
    waitUntil: 'domcontentloaded',
    timeout: 60_000,
  })
  await page.waitForTimeout(10_000)

  if (!ready || !cold || !noData) {
    if (!noData) {
      throw new Error(
        `honest live states incomplete: ready=${Boolean(ready)} cold=${Boolean(cold)} no_data=false`,
      )
    }
    await page.getByText('Nessun dato', { exact: true }).first().waitFor()
    console.log(
      JSON.stringify({
        live_http_status: historyResponse.status(),
        real_entries_checked: history.length,
        real_athlete: true,
        ready_available: Boolean(ready),
        cold_start_available: Boolean(cold),
        no_data: { code: noData.metric.code, label: 'Nessun dato' },
        acceptance_complete: false,
        blocker: 'shared athlete has no producer wellness history',
      }),
    )
    process.exitCode = 2
  } else {
    const readyLabel = directionLabels[ready.metric.vs_normal]
    await page.getByText(readyLabel, { exact: true }).first().waitFor()
    const readyDetail = page
      .locator('[data-baseline-family="wellness"] details')
      .filter({ hasText: readyLabel })
      .first()
    await readyDetail.locator('summary').click()
    await readyDetail.getByText('Valore registrato:', { exact: false }).waitFor()
    const registeredValue = (await readyDetail.locator('strong').first().textContent()) ?? ''
    if (!registeredValue.includes(String(ready.metric.current))) {
      throw new Error('the ready metric absolute value is missing from its drill-down')
    }

    await page.getByText('Baseline in costruzione', { exact: false }).first().waitFor()
    await page.getByText('Nessun dato', { exact: true }).first().waitFor()

    const zScoreVisible = await page.getByText(/z-score|deviazioni standard|\bz\s*=/i).count()
    if (zScoreVisible !== 0) {
      throw new Error('a raw z-score is visible in the live coach surface')
    }

    console.log(
      JSON.stringify({
        live_http_status: historyResponse.status(),
        real_entries_checked: history.length,
        real_athlete: true,
        ready: { code: ready.metric.code, current: ready.metric.current, label: readyLabel },
        cold_start: {
          code: cold.metric.code,
          current: cold.metric.current,
          label: 'Baseline in costruzione',
        },
        no_data: { code: noData.metric.code, label: 'Nessun dato' },
        absolute_value_drill_down: true,
        raw_z_score_visible: false,
        acceptance_complete: true,
      }),
    )
  }
} finally {
  await browser.close()
}
