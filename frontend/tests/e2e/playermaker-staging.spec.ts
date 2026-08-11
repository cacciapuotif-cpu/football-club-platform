import { readFileSync } from 'node:fs'
import { expect, test } from '@playwright/test'

type VerificationRecord = {
  athlete_id: string
  player_id: string
  session_id: string
  date: string
  total_distance_m?: number
}

type ImportReport = {
  input_sha256: string
  pseudonymous_athletes: number
  training_load_rows: number
  wearable_session_rows: number
  rpe_rows: number
  srpe_rows: number
  player_load_rows: number
  catalog_metric_codes: number
  export_metric_columns_matched: number
  verification: {
    mature: VerificationRecord
    immature: VerificationRecord | null
  }
}

const report = JSON.parse(readFileSync('/results/import-report.json', 'utf8')) as ImportReport
const apiBase = 'http://backend:8000/api/v1'
const teamId = '3f4eb8ea-b172-4b96-91bd-29690d4b9b8d'

test('objective pipeline is live while questionnaire surfaces stay honestly empty', async ({ page, request }) => {
  expect(report.input_sha256).toHaveLength(64)
  expect(report.pseudonymous_athletes).toBeGreaterThan(0)
  expect(report.training_load_rows).toBe(report.wearable_session_rows)
  expect(report.catalog_metric_codes).toBe(93)
  expect(report.export_metric_columns_matched).toBeGreaterThan(0)
  expect(report.rpe_rows).toBe(0)
  expect(report.srpe_rows).toBe(0)
  expect(report.player_load_rows).toBe(0)

  const mature = report.verification.mature
  const metricsResponse = await request.get(
    `${apiBase}/athletes/${mature.athlete_id}/metrics?as_of=${mature.date}`,
  )
  expect(metricsResponse.ok()).toBeTruthy()
  const metrics = (await metricsResponse.json()).metrics as Array<{
    code: string
    current: number | null
    baseline_ready: boolean
    vs_normal: string | null
  }>
  const byCode = new Map(metrics.map((metric) => [metric.code, metric]))
  expect(byCode.get('external_load_distance')).toMatchObject({
    current: mature.total_distance_m,
    baseline_ready: true,
  })
  expect(byCode.get('external_load_distance')?.vs_normal).toMatch(/below|within|above/)
  expect(byCode.get('sprint_distance')).toMatchObject({ baseline_ready: true })
  expect(byCode.get('wellness_index')?.current).toBeNull()
  expect(byCode.get('srpe_load')?.current).toBeNull()

  const readiness = await request.get(`${apiBase}/athletes/${mature.athlete_id}/readiness`)
  expect(readiness.ok()).toBeTruthy()
  expect(await readiness.json()).toMatchObject({
    state: 'insufficient_data',
    baseline_ready: false,
    factors: [],
  })

  const forecast = await request.get(
    `${apiBase}/athletes/${mature.athlete_id}/forecast?target=readiness`,
  )
  expect(forecast.ok()).toBeTruthy()
  expect(await forecast.json()).toMatchObject({ status: 'baseline', points: [] })

  const externalForecast = await request.get(
    `${apiBase}/athletes/${mature.athlete_id}/forecast?target=external_load_distance`,
  )
  expect(externalForecast.ok()).toBeTruthy()
  expect(await externalForecast.json()).toMatchObject({
    target: 'external_load_distance',
    model: 'rolling-median-14-v1',
    status: 'unvalidated',
    points: [],
  })

  const insights = await request.get(`${apiBase}/insights/today?team_id=${teamId}`)
  expect(insights.ok()).toBeTruthy()
  expect(await insights.json()).toMatchObject({ cold_start: true, cards: [] })

  const assistant = await request.post(`${apiBase}/insights/assistant`, {
    data: {
      team_id: teamId,
      athlete_id: mature.athlete_id,
      prompt: 'Qual è la readiness?',
    },
  })
  expect(assistant.ok()).toBeTruthy()
  expect(await assistant.json()).toMatchObject({ status: 'no_data', answer: 'Nessun dato.' })

  await page.goto(`/sessions/${mature.session_id}`)
  await expect(page.getByText('Carico esterno (distanza)', { exact: true }).first()).toBeVisible()
  await expect(
    page.getByText(/Sotto il suo normale|Entro il suo normale|Sopra il suo normale/, { exact: true }).first(),
  ).toBeVisible()
  await expect(page.getByText(/520(?:\D|$)/)).toHaveCount(0)
  await expect(page.getByText(/Atleta STG-[0-9a-f]{10}/).first()).toBeVisible()

  if (report.verification.immature) {
    await page.goto(`/sessions/${report.verification.immature.session_id}`)
    await expect(page.getByText(/Baseline in costruzione/).first()).toBeVisible()
  }

  await page.goto('/')
  await expect(page.getByRole('heading', { name: 'Insights', exact: true })).toBeVisible()
  await expect(page.getByText('Baseline in costruzione', { exact: true }).first()).toBeVisible()
  await expect(page.getByText('Nessun dato.', { exact: true }).first()).toBeVisible()
  await expect(page.getByText('Proiezione carico esterno in validazione.', { exact: true }).first()).toBeVisible()
})
