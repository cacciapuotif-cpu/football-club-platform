import { expect, test, type Page } from '@playwright/test'

const playerId = '11111111-1111-4111-8111-111111111111'
const athleteId = '22222222-2222-4222-8222-222222222222'
const teamId = '33333333-3333-4333-8333-333333333333'
const sessionId = '44444444-4444-4444-8444-444444444444'

const readyMetrics = [
  {
    code: 'wellness_index',
    current: 2,
    baseline_mean: 4,
    baseline_sd: 1,
    z: -2,
    vs_normal: 'below',
    baseline_ready: true,
  },
  {
    code: 'energy',
    current: 4,
    baseline_mean: 4,
    baseline_sd: 0,
    z: null,
    vs_normal: 'within',
    baseline_ready: true,
  },
  {
    code: 'srpe_load',
    current: 620,
    baseline_mean: 400,
    baseline_sd: 100,
    z: 2.2,
    vs_normal: 'above',
    baseline_ready: true,
  },
  {
    code: 'external_load_distance',
    current: 6200,
    baseline_mean: 4000,
    baseline_sd: 1000,
    z: 2.2,
    vs_normal: 'above',
    baseline_ready: true,
  },
  {
    code: 'sprint_distance',
    current: 180,
    baseline_mean: 180,
    baseline_sd: 0,
    z: null,
    vs_normal: 'within',
    baseline_ready: true,
  },
]

async function authorize(page: Page) {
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

test.describe('Baseline individuale render-only', () => {
  test.beforeEach(async ({ page }) => {
    await authorize(page)
  })

  test('Wellness renders relative labels, drill-down values, cold-start and no-data', async ({ page }) => {
    await page.route('**/api/v1/players?limit=300', (route) => route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify([
        { id: playerId, first_name: 'Luca', last_name: 'Rossi', role_primary: 'MF' },
      ]),
    }))
    await page.route('**/api/v1/teams?page=1&page_size=100', (route) => route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({ teams: [] }),
    }))
    await page.route('**/api/v1/wellness?*', (route) => route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify([
        {
          id: '55555555-5555-4555-8555-555555555555',
          date: '2026-08-10',
          player_id: playerId,
          athlete_id: athleteId,
          sleep_hours: 7.5,
          sleep_quality: 4,
          fatigue_rating: 2,
          stress_rating: 2,
          mood_rating: 4,
          hydration_rating: 4,
          training_load: 620,
          metrics: readyMetrics,
        },
        {
          id: '66666666-6666-4666-8666-666666666666',
          date: '2026-08-09',
          player_id: playerId,
          athlete_id: athleteId,
          metrics: [{
            code: 'wellness_index',
            current: 3.5,
            baseline_mean: null,
            baseline_sd: null,
            z: null,
            vs_normal: null,
            baseline_ready: false,
          }],
        },
        {
          id: '77777777-7777-4777-8777-777777777777',
          date: '2026-08-08',
          player_id: playerId,
          athlete_id: athleteId,
          metrics: [],
        },
      ]),
    }))
    await page.route('**/api/v1/players/*/athlete-id', (route) => route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({ athlete_id: athleteId }),
    }))
    await page.route('**/api/v1/athletes/*/readiness', (route) => route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        athlete_id: athleteId,
        as_of: '2026-08-10',
        state: 'baseline',
        baseline_ready: false,
        days_remaining: 10,
        factors: [],
      }),
    }))
    await page.route('**/api/v1/athletes/*/forecast**', (route) => route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        target: 'readiness',
        model: null,
        status: 'baseline',
        days_remaining: 10,
        points: [],
      }),
    }))

    await page.goto('/wellness')

    await expect(page.getByText('Sotto il suo normale', { exact: true })).toBeVisible()
    await expect(page.getByText('Entro il suo normale', { exact: true }).first()).toBeVisible()
    await expect(page.getByText('Sopra il suo normale', { exact: true })).toBeVisible()
    await expect(page.getByText(/3.5.*Baseline in costruzione/)).toBeVisible()
    await expect(page.getByText('Nessun dato', { exact: true }).first()).toBeVisible()
    await expect(page.getByText(/z-score|z =|deviazioni standard/i)).toHaveCount(0)

    await page.locator('.ng-page details').first().locator('summary').click()
    await expect(page.getByText('Valore registrato:').first()).toBeVisible()
    await expect(page.getByText('2 pt', { exact: true })).toBeVisible()
    await expect(page.getByText('Normale personale: 4 pt', { exact: true })).toBeVisible()
  })

  test('Session detail uses the same component for athlete load and sprint', async ({ page }) => {
    await page.route(`**/api/v1/sessions/${sessionId}`, (route) => route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        session: {
          session_id: sessionId,
          team_id: teamId,
          type: 'training',
          start_ts: '2026-08-10T10:00:00Z',
          end_ts: '2026-08-10T11:30:00Z',
          rpe_avg: 7,
          load: 630,
          notes: 'Allenamento mattina',
        },
        participation: [{
          athlete_id: athleteId,
          rpe: 7,
          load: 630,
          status: 'completed',
          metrics: readyMetrics,
        }],
      }),
    }))
    await page.route(`**/api/v1/sessions/${sessionId}/wellness_snapshot**`, (route) => route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        session_id: sessionId,
        window_days: 2,
        window_start: '2026-08-08T10:00:00Z',
        window_end: '2026-08-12T10:00:00Z',
        athletes: [athleteId],
        metrics: [],
        predictions: [],
        alerts: [],
      }),
    }))
    await page.route('**/api/v1/wellness/athletes/*/context**', (route) => route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        athlete_id: athleteId,
        player: { player_id: playerId, full_name: 'Luca Rossi', role: 'MF', team_id: teamId },
        range_start: '2026-07-27T00:00:00Z',
        range_end: '2026-08-10T23:59:59Z',
        latest_features: [],
        readiness_trend: [],
        recent_sessions: [],
        alerts: [],
      }),
    }))

    await page.goto(`/sessions/${sessionId}`)

    await expect(page.getByRole('columnheader', { name: 'Carico e sprint vs normale' })).toBeVisible()
    await expect(page.getByText('Sopra il suo normale', { exact: true })).toBeVisible()
    await expect(page.getByText('Entro il suo normale', { exact: true })).toBeVisible()
    await expect(page.getByText('Load 630')).toHaveCount(0)
    await expect(page.getByText('RPE 7')).toHaveCount(0)
  })
})
