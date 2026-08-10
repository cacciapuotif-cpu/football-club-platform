import { chromium } from '@playwright/test'

const baseUrl = process.env.LIVE_BASE_URL?.trim()
const accessToken = process.env.SMOKE_ACCESS_TOKEN?.trim()

if (!baseUrl || !accessToken) {
  throw new Error('LIVE_BASE_URL and SMOKE_ACCESS_TOKEN are required')
}

const browser = await chromium.launch({ headless: true })
const page = await browser.newPage()
const unexpectedMutations = []
const liveResponses = new Map()

try {
  await page.addInitScript(() => {
    window.localStorage.setItem('nextgoal_refresh_token', 'read-only-live-smoke')
  })

  // Authenticate the browser without sending a POST to the live API.
  await page.route('**/api/v1/auth/refresh', (route) => route.fulfill({
    status: 200,
    contentType: 'application/json',
    body: JSON.stringify({
      access_token: accessToken,
      refresh_token: 'read-only-live-smoke',
      token_type: 'bearer',
      user_id: '82fd8152-5d5b-4fd9-879d-8e5b032677df',
      role: 'ADMIN',
    }),
  }))

  page.on('request', (request) => {
    if (request.method() !== 'GET' && !request.url().includes('/api/v1/auth/refresh')) {
      unexpectedMutations.push(`${request.method()} ${request.url()}`)
    }
  })
  page.on('response', (response) => {
    const url = response.url()
    if (url.includes('/api/v1/teams') || url.includes('/api/v1/insights/today')) {
      liveResponses.set(url.includes('/insights/today') ? 'insights' : 'teams', response.status())
    }
  })

  const insightsResponse = page.waitForResponse((response) => response.url().includes('/api/v1/insights/today'))
  await page.goto(baseUrl, { waitUntil: 'domcontentloaded' })
  await page.getByRole('heading', { name: 'Da notare' }).waitFor()
  await insightsResponse

  if (unexpectedMutations.length > 0) {
    throw new Error(`Live smoke attempted mutations: ${unexpectedMutations.join(', ')}`)
  }
  if (liveResponses.get('teams') !== 200 || liveResponses.get('insights') !== 200) {
    throw new Error(`Live GET status mismatch: ${JSON.stringify(Object.fromEntries(liveResponses))}`)
  }
  if (await page.getByText('Insight non disponibili').count()) {
    throw new Error('The live home failed closed despite healthy contracts')
  }

  const coldStart = await page.getByText(/Sto costruendo i baseline/).count()
  const empty = await page.getByText('Nulla di rilevante oggi').count()
  const cards = await page.getByRole('article').count()
  if (coldStart + empty + cards === 0) {
    throw new Error('No honest Phase 2 UI state was rendered')
  }

  if (coldStart) {
    const text = await page.getByText(/Sto costruendo i baseline/).textContent()
    if (!text?.includes('28 giorni')) throw new Error(`Unexpected cold-start text: ${text}`)
  }
  if (cards) {
    const series = await page.locator('article figure polyline').count()
    if (series !== cards * 2) throw new Error(`Expected two overlay series per card, got ${series}`)
  }

  console.log(JSON.stringify({
    live_get_status: Object.fromEntries(liveResponses),
    ui_state: coldStart ? 'cold_start' : empty ? 'empty' : 'cards',
    cards,
    unexpected_mutations: unexpectedMutations.length,
  }))
} finally {
  await browser.close()
}
