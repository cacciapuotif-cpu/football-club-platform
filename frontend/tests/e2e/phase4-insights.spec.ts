import { expect, test, type Page } from '@playwright/test'

const teamId = '11111111-1111-4111-8111-111111111111'
const playerId = '22222222-2222-4222-8222-222222222222'
const athleteId = '33333333-3333-4333-8333-333333333333'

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
}

test.describe('Phase 4 adversarial surfaces', () => {
  test.beforeEach(async ({ page }) => {
    await authorize(page)
  })

  test('renders Contract 4 only and does not expose extra raw fields', async ({ page }) => {
    await page.route('**/api/v1/questionnaires/dispatch-summary**', (route) => route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        window: '7d',
        sent: 7,
        delivered: null,
        opted_out: 1,
        failed: 2,
        responded: 3,
        response_rate: 0.5,
        phone: '+390000000000',
        whatsapp_dispatch_log: [{ provider_msg_id: 'raw-secret' }],
      }),
    }))
    await page.route('**/api/v1/questionnaires', (route) => route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify([]),
    }))

    await page.goto('/questionnaires')

    await expect(page.getByRole('heading', { name: 'Loop WhatsApp · ultimi 7 giorni' })).toBeVisible()
    await expect(page.getByText('50%', { exact: true })).toBeVisible()
    await expect(page.getByText('non disponibile', { exact: true })).toBeVisible()
    await expect(page.getByText('+390000000000')).toHaveCount(0)
    await expect(page.getByText('raw-secret')).toHaveCount(0)
  })

  test('shows no-dispatch state without fabricating a zero rate', async ({ page }) => {
    await page.route('**/api/v1/questionnaires/dispatch-summary**', (route) => route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        window: '7d', sent: 0, delivered: null, opted_out: 0,
        failed: 0, responded: 0, response_rate: null,
      }),
    }))
    await page.route('**/api/v1/questionnaires', (route) => route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify([]),
    }))

    await page.goto('/questionnaires')

    await expect(page.getByText('nessun invio ancora', { exact: true })).toBeVisible()
    await expect(page.getByText('0%', { exact: true })).toHaveCount(0)
  })

  test('presents one Insights section and renders assistant answers server-side', async ({ page }) => {
    await page.route('**/api/v1/insights/today**', (route) => route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({ cold_start: false, days_remaining: null, cards: [] }),
    }))
    await page.route('**/api/v1/players?limit=300&is_active=true', (route) => route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify([{ id: playerId, first_name: 'Luca', last_name: 'Rossi' }]),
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
        athlete_id: athleteId, as_of: '2026-08-11', state: 'baseline',
        baseline_ready: false, days_remaining: 12, factors: [],
      }),
    }))
    await page.route('**/api/v1/athletes/*/forecast**', (route) => route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        target: 'readiness', model: null, status: 'baseline',
        days_remaining: 12, points: [],
      }),
    }))
    await page.route('**/api/v1/insights/assistant', async (route) => {
      const body = route.request().postDataJSON()
      expect(body.prompt).toBe('Qual è il rischio infortunio?')
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          status: 'no_data',
          answer: 'Nessun dato.',
          caveats: ['La richiesta non coincide con un dato validato.'],
          evidence: [],
        }),
      })
    })

    await page.goto('/')

    await expect(page.getByRole('heading', { name: 'Insights', exact: true })).toBeVisible()
    await expect(page.getByRole('heading', { name: 'Insights', exact: true })).toHaveCount(1)
    await expect(page.getByRole('heading', { name: 'Da notare' })).toBeVisible()
    await expect(page.getByRole('heading', { name: 'Readiness e proiezione' })).toBeVisible()
    await expect(page.getByRole('heading', { name: 'Assistente NextGoal' })).toBeVisible()
    await expect(page.getByRole('link', { name: /Registro alert/ })).toHaveAttribute('href', '/alerts')
    await expect(page.getByRole('link', { name: /Consigli e confronto/ })).toHaveAttribute('href', '/monitoring')

    const primaryPaths = await page.locator('nav[aria-label="Primary"] a').evaluateAll((links) => (
      links.map((link) => link.getAttribute('href'))
    ))
    expect(primaryPaths).toEqual([
      '/', '/players', '/teams', '/sessions', '/video-analysis',
      '/wellness', '/questionnaires', '/report', '/data-hub', '/sync-monitoring',
    ])

    await page.locator('#assistant select').selectOption(playerId)
    await page.locator('#assistant textarea').fill('Qual è il rischio infortunio?')
    await page.locator('#assistant').getByRole('button', { name: 'Chiedi', exact: true }).click()
    await expect(page.locator('#assistant').getByText('Nessun dato.', { exact: true })).toBeVisible()

    await page.goto('/ml-predictive')
    await expect(page).toHaveURL(/\/#readiness$/)
    await expect(page.getByRole('heading', { name: 'Readiness e proiezione' })).toBeVisible()
  })
})
