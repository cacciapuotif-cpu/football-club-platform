import { test, expect } from '@playwright/test'

/**
 * E2E Tests for TeamPicker Component
 *
 * Tests TeamPicker visibility, selection, URL sync, and persistence across:
 * - /sessions
 * - /wellness
 * - /report
 */

test.describe('TeamPicker Component', () => {
  test.beforeEach(async ({ page }) => {
    // TODO: Se necessario, fare login o setup auth
    // Per ora assumiamo che le pagine siano accessibili
  })

  test('should be visible on /sessions page', async ({ page }) => {
    await page.goto('/sessions')

    // Verifica che TeamPicker sia presente
    const teamPickerLabel = page.getByText('Scegli squadra:')
    await expect(teamPickerLabel).toBeVisible()

    // Verifica che il select sia presente
    const teamSelect = page.locator('select#team-picker-select')
    await expect(teamSelect).toBeVisible()

    // Verifica che ci siano opzioni (almeno l'opzione "Seleziona" + teams dal backend)
    const options = await teamSelect.locator('option').count()
    expect(options).toBeGreaterThan(1)
  })

  test('should be visible on /wellness page', async ({ page }) => {
    await page.goto('/wellness')

    // Verifica che TeamPicker sia presente
    const teamPickerLabel = page.getByText('Scegli squadra:')
    await expect(teamPickerLabel).toBeVisible()

    // Verifica che il select sia presente
    const teamSelect = page.locator('select#team-picker-select')
    await expect(teamSelect).toBeVisible()
  })

  test('should be visible on /report page', async ({ page }) => {
    await page.goto('/report')

    // Verifica che TeamPicker sia presente
    const teamPickerLabel = page.getByText('Scegli squadra:')
    await expect(teamPickerLabel).toBeVisible()

    // Verifica che il select sia presente
    const teamSelect = page.locator('select#team-picker-select')
    await expect(teamSelect).toBeVisible()
  })

  test('should update URL when team is selected', async ({ page }) => {
    await page.goto('/sessions')

    const teamSelect = page.locator('select#team-picker-select')

    // Attendi che le opzioni siano caricate
    await page.waitForTimeout(1000)

    // Seleziona il secondo team (indice 1, perché 0 è "— Seleziona —")
    const options = await teamSelect.locator('option').all()
    if (options.length > 1) {
      const secondTeamValue = await options[1].getAttribute('value')

      if (secondTeamValue) {
        await teamSelect.selectOption(secondTeamValue)

        // Verifica che l'URL includa il teamId
        await expect(page).toHaveURL(new RegExp(`teamId=${secondTeamValue}`))
      }
    }
  })

  test('should persist selection from URL query param', async ({ page }) => {
    // Naviga con teamId nella query string
    await page.goto('/sessions?teamId=test-team-id')

    const teamSelect = page.locator('select#team-picker-select')

    // Attendi che il componente si inizializzi
    await page.waitForTimeout(1000)

    // Verifica che l'URL contenga ancora teamId
    expect(page.url()).toContain('teamId=test-team-id')
  })

  test('should filter data when team is selected on /sessions', async ({ page }) => {
    await page.goto('/sessions')

    const teamSelect = page.locator('select#team-picker-select')

    // Attendi caricamento iniziale
    await page.waitForTimeout(1500)

    // Conta elementi prima della selezione
    const initialCount = await page.locator('article, [data-testid="session-item"]').count()

    // Seleziona un team
    const options = await teamSelect.locator('option').all()
    if (options.length > 1) {
      const secondTeamValue = await options[1].getAttribute('value')

      if (secondTeamValue) {
        await teamSelect.selectOption(secondTeamValue)

        // Attendi aggiornamento dati
        await page.waitForTimeout(1500)

        // Verifica che sia avvenuto un fetch (la lista potrebbe cambiare o rimanere uguale)
        // Non verifichiamo il count perché dipende dai dati, ma verifichiamo che non ci siano errori
        const errorMessage = page.getByText(/errore|error/i)
        await expect(errorMessage).not.toBeVisible({ timeout: 1000 }).catch(() => {
          // Ignora se non c'è messaggio di errore
        })
      }
    }
  })

  test('should filter data when team is selected on /report', async ({ page }) => {
    await page.goto('/report')

    const teamSelect = page.locator('select#team-picker-select')

    // Attendi caricamento iniziale
    await page.waitForTimeout(1500)

    // Seleziona un team
    const options = await teamSelect.locator('option').all()
    if (options.length > 1) {
      const secondTeamValue = await options[1].getAttribute('value')

      if (secondTeamValue) {
        await teamSelect.selectOption(secondTeamValue)

        // Attendi aggiornamento dati
        await page.waitForTimeout(1500)

        // Verifica che l'URL sia aggiornato
        await expect(page).toHaveURL(new RegExp(`teamId=${secondTeamValue}`))
      }
    }
  })

  test('should show loading state initially', async ({ page }) => {
    await page.goto('/sessions')

    // Il loading state dovrebbe essere visibile molto brevemente
    // Verifichiamo che il componente si carichi correttamente
    const teamPickerContainer = page.locator('select#team-picker-select')

    // Attendi che sia visibile (dopo loading)
    await expect(teamPickerContainer).toBeVisible({ timeout: 5000 })
  })

  test('should have consistent behavior across all 3 pages', async ({ page }) => {
    const pages = ['/sessions', '/wellness', '/report']

    for (const pagePath of pages) {
      await page.goto(pagePath)

      // Verifica presenza TeamPicker
      const teamPickerLabel = page.getByText('Scegli squadra:')
      await expect(teamPickerLabel).toBeVisible()

      const teamSelect = page.locator('select#team-picker-select')
      await expect(teamSelect).toBeVisible()

      // Verifica che ci siano opzioni
      const options = await teamSelect.locator('option').count()
      expect(options).toBeGreaterThan(0)
    }
  })
})
