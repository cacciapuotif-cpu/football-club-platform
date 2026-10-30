import { expect, test, type Page } from '@playwright/test'

const teamId = '11111111-1111-4111-8111-111111111111'
const firstAthleteId = '22222222-2222-4222-8222-222222222222'
const secondAthleteId = '33333333-3333-4333-8333-333333333333'

const overlay = {
  unit: 'z_score',
  series: [
    {
      code: 'external_load_z',
      label: 'Carico esterno',
      points: [
        { date: '2026-08-05', value: 0.4 },
        { date: '2026-08-06', value: 1.2 },
        { date: '2026-08-07', value: 1.5 },
      ],
    },
    {
      code: 'wellness_z',
      label: 'Wellness',
      points: [
        { date: '2026-08-05', value: -0.2 },
        { date: '2026-08-06', value: -1.1 },
        { date: '2026-08-07', value: -1.4 },
      ],
    },
  ],
}

async function authorizeAndRouteTeam(page: Page) {
  await page.addInitScript(() => {
    window.localStorage.setItem('nextgoal_refresh_token', 'e2e-refresh-token')
  })
  await page.route('**/api/v1/auth/refresh', (route) => route.fulfill({
    status: 200,
    contentType: 'application/json',
    body: JSON.stringify({
      access_token: 'e2e-access-token',
      refresh_token: 'e2e-refresh-token',
      token_type: 'bearer',
      user_id: 'e2e-authorized-staff',
      role: 'coach',
    }),
  }))
  await page.route('**/api/v1/teams', (route) => route.fulfill({
    status: 200,
    contentType: 'application/json',
    body: JSON.stringify({
      teams: [{
        id: teamId,
        name: 'Prima Squadra',
        category: 'Senior',
        organization_id: '44444444-4444-4444-8444-444444444444',
        created_at: '2026-08-01T00:00:00Z',
        updated_at: '2026-08-01T00:00:00Z',
      }],
      total: 1,
      page: 1,
      page_size: 20,
      pages: 1,
    }),
  }))
  await page.route('**/api/v1/players?limit=300&is_active=true', (route) => route.fulfill({
    status: 200,
    contentType: 'application/json',
    body: JSON.stringify([]),
  }))
}

test.describe('Home insight-first render-only', () => {
  test.beforeEach(async ({ page }) => {
    await authorizeAndRouteTeam(page)
  })

  test('renders exactly the cards received, both overlay series, and drill-down links', async ({ page }) => {
    const cards = [
      {
        athlete_id: firstAthleteId,
        athlete_name: 'L. Bianchi',
        headline: 'Carico esterno sopra il suo normale si accompagna a wellness sotto il suo normale — vale un check',
        overlay,
        drill_down_url: `/athletes/${firstAthleteId}`,
      },
      {
        athlete_id: secondAthleteId,
        athlete_name: 'M. Rossi',
        headline: 'Sonno sotto il suo normale da più giorni — vale un check',
        overlay,
        drill_down_url: `/athletes/${secondAthleteId}`,
      },
    ]
    await page.route('**/api/v1/insights/today**', (route) => route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({ cold_start: false, days_remaining: null, cards, objective_cards: [] }),
    }))

    await page.goto('/')

    await expect(page.getByRole('heading', { name: 'Da notare' })).toBeVisible()
    const renderedCards = page.getByRole('link').filter({ has: page.getByRole('article') })
    await expect(renderedCards).toHaveCount(cards.length)
    await expect(renderedCards.nth(0).locator('p').getByText('L. Bianchi', { exact: true })).toBeVisible()
    await expect(renderedCards.nth(1).locator('p').getByText('M. Rossi', { exact: true })).toBeVisible()
    await expect(page.getByRole('img', { name: /Carico esterno e Wellness/i }).first()).toBeVisible()
    await expect(renderedCards.locator('figure polyline')).toHaveCount(cards.length * 2)
    await expect(page.locator('#feed').getByText(/causa|perché/i)).toHaveCount(0)
    await expect(renderedCards.first()).toHaveAttribute('href', `/athletes/${firstAthleteId}`)
  })

  test('shows the honest empty state and no cards', async ({ page }) => {
    await page.route('**/api/v1/insights/today**', (route) => route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({ cold_start: false, days_remaining: null, cards: [], objective_cards: [] }),
    }))

    await page.goto('/')
    await expect(page.getByText('Nulla di rilevante oggi')).toBeVisible()
    await expect(page.locator('#feed').getByRole('article')).toHaveCount(0)
  })

  test('shows objective cards during psychological burn-in and remains mobile-safe', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 812 })
    await page.route('**/api/v1/insights/today**', (route) => route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        cold_start: true,
        days_remaining: 11,
        cards: [],
        objective_cards: [{
          athlete_id: firstAthleteId,
          athlete_name: 'L. Bianchi',
          team_name: 'Under 17',
          metric: 'touches_per_min',
          priority: 'low',
          message: 'Coinvolgimento tecnico sotto la squadra.',
          coach_note: 'Tocchi al minuto: 7 vs mediana squadra 10',
          evidence: 'tocchi al minuto al 70% della mediana squadra',
          ratio: 0.7,
          drill_down_url: '/monitoring',
        }],
      }),
    }))

    await page.goto('/')
    await expect(page.getByText('Dato oggettivo · oltre il gate')).toBeVisible()
    await expect(page.getByText('Coinvolgimento tecnico sotto la squadra.')).toBeVisible()
    await expect(page.getByText(/Baseline psicologico in costruzione/)).toBeVisible()
    await expect(page.getByText(/mancano 11 giorni/)).toBeVisible()
    await expect(page.getByRole('heading', { name: 'Nulla di rilevante oggi' })).toHaveCount(0)
    const horizontalOverflow = await page.evaluate(() => (
      document.documentElement.scrollWidth > document.documentElement.clientWidth
    ))
    expect(horizontalOverflow).toBe(false)
  })

  test('uses full empty state only when neither objective nor psychological signals exist', async ({ page }) => {
    await page.route('**/api/v1/insights/today**', (route) => route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        cold_start: true,
        days_remaining: 28,
        cards: [],
        objective_cards: [],
      }),
    }))

    await page.goto('/')
    await expect(page.getByText('Nulla di rilevante oggi')).toBeVisible()
    await expect(page.getByText(/Baseline psicologico in costruzione/)).toBeVisible()
    await expect(page.locator('#feed').getByRole('article')).toHaveCount(0)
  })

  test('fails closed when the insight BFF is unavailable', async ({ page }) => {
    await page.route('**/api/v1/insights/today**', (route) => route.fulfill({ status: 503 }))

    await page.goto('/')
    await expect(page.getByText('Insight non disponibili')).toBeVisible()
    await expect(page.getByText('Nessuna card mostrata senza una risposta valida del servizio.')).toBeVisible()
    await expect(page.locator('#feed').getByRole('article')).toHaveCount(0)
  })

  test('does not fabricate an empty feed when no team is authorized', async ({ page }) => {
    let insightRequests = 0
    await page.unroute('**/api/v1/teams')
    await page.route('**/api/v1/teams', (route) => route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({ teams: [], total: 0, page: 1, page_size: 20, pages: 0 }),
    }))
    await page.route('**/api/v1/insights/today**', (route) => {
      insightRequests += 1
      return route.abort()
    })

    await page.goto('/')
    await expect(page.getByText('Nessuna squadra autorizzata')).toBeVisible()
    expect(insightRequests).toBe(0)
    await expect(page.locator('#feed').getByRole('article')).toHaveCount(0)
  })
})
