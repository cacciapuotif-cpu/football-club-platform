import { expect, test, type Page } from '@playwright/test'

const playerId = '11111111-1111-4111-8111-111111111111'
const athleteId = '22222222-2222-4222-8222-222222222222'

const readiness = {
  athlete_id: athleteId,
  as_of: '2026-08-09',
  state: 'amber',
  baseline_ready: true,
  days_remaining: null,
  factors: [
    { code: 'wellness_z', direction: 'below', vs_baseline: -1.2 },
    { code: 'srpe_load', direction: 'above', vs_baseline: 0.8 },
  ],
}

async function routeRoster(page: Page) {
  await page.route('**/api/v1/players?**', (route) => route.fulfill({
    status: 200,
    contentType: 'application/json',
    body: JSON.stringify([
      { id: playerId, first_name: 'Luca', last_name: 'Bianchi', role_primary: 'MF' },
    ]),
  }))
  await page.route(`**/api/v1/players/${playerId}/athlete-id`, (route) => route.fulfill({
    status: 200,
    contentType: 'application/json',
    body: JSON.stringify({ athlete_id: athleteId }),
  }))
}

async function authorizeStaffView(page: Page) {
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
}

test.describe('Honest readiness surface', () => {
  test.beforeEach(async ({ page }) => {
    await authorizeStaffView(page)
    await routeRoster(page)
  })

  test('renders state, icon, individualized factors and widening uncertainty band', async ({ page }) => {
    await page.route(`**/api/v1/athletes/${athleteId}/readiness`, (route) => route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify(readiness),
    }))
    await page.route(`**/api/v1/athletes/${athleteId}/forecast**`, (route) => {
      const target = new URL(route.request().url()).searchParams.get('target')
      if (target === 'external_load_distance') {
        return route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify({
            target,
            model: 'rolling-median-14-v1',
            status: 'unvalidated',
            days_remaining: null,
            points: [],
          }),
        })
      }
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          target: 'readiness',
          model: 'readiness-v2',
          status: 'validated',
          days_remaining: null,
          points: [
            { horizon_date: '2026-08-10', point: 0.7, lower: 0.64, upper: 0.76 },
            { horizon_date: '2026-08-12', point: 0.68, lower: 0.56, upper: 0.8 },
            { horizon_date: '2026-08-16', point: 0.65, lower: 0.45, upper: 0.85 },
          ],
        }),
      })
    })

    await page.goto('/ml-predictive')

    await expect(page.getByRole('article').getByText('Luca Bianchi')).toBeVisible()
    await expect(page.getByText('Readiness ambra')).toBeVisible()
    await expect(page.getByText('Wellness sotto il suo normale')).toBeVisible()
    await expect(page.getByText('Carico in aumento rispetto al suo normale')).toBeVisible()
    await expect(page.getByRole('img', { name: /intervallo di incertezza/i })).toBeVisible()
    await expect(page.locator('polygon')).toBeVisible()
    await expect(page.getByText('Proiezione, non predizione certa.')).toBeVisible()
    await expect(page.getByText(/Rischio\s*%/i)).toHaveCount(0)
    await expect(page.getByText(/rischio infortunio/i)).toHaveCount(0)
  })

  test('shows validation and baseline states without publishing points', async ({ page }) => {
    await page.route(`**/api/v1/athletes/${athleteId}/readiness`, (route) => route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({ ...readiness, state: 'baseline', baseline_ready: false, days_remaining: 9, factors: [] }),
    }))
    await page.route(`**/api/v1/athletes/${athleteId}/forecast**`, (route) => route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({ target: 'readiness', model: null, status: 'baseline', days_remaining: 9, points: [] }),
    }))

    await page.goto('/ml-predictive')
    await expect(page.getByText('Baseline in costruzione')).toBeVisible()
    await expect(page.getByText('Sto costruendo il baseline — mancano 9 giorni.')).toBeVisible()
    await expect(page.locator('polygon')).toHaveCount(0)
  })

  test('shows the validation message and no points for an unvalidated model', async ({ page }) => {
    await page.route(`**/api/v1/athletes/${athleteId}/readiness`, (route) => route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify(readiness),
    }))
    await page.route(`**/api/v1/athletes/${athleteId}/forecast**`, (route) => route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({ target: 'readiness', model: null, status: 'unvalidated', days_remaining: null, points: [] }),
    }))

    await page.goto('/ml-predictive')
    await expect(page.getByText('Proiezione in validazione.')).toBeVisible()
    await expect(page.locator('polygon')).toHaveCount(0)
  })

  test('fails closed to no data when the BFF is unavailable', async ({ page }) => {
    await page.route(`**/api/v1/athletes/${athleteId}/readiness`, (route) => route.fulfill({ status: 503 }))
    await page.route(`**/api/v1/athletes/${athleteId}/forecast**`, (route) => route.fulfill({ status: 503 }))

    await page.goto('/ml-predictive')
    await expect(page.getByText('Nessun dato').first()).toBeVisible()
    await expect(page.getByText('Nessun dato sufficiente per descrivere i fattori.')).toBeVisible()
    await expect(page.getByText(/Rischio\s*%/i)).toHaveCount(0)
    await expect(page.locator('text=0%')).toHaveCount(0)
  })
})
