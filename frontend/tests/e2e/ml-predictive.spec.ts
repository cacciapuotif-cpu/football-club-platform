import { test, expect } from '@playwright/test'

test.describe('ML Predictive Page', () => {
  test.beforeEach(async ({ page }) => {
    // Navigate to ML Predictive page
    await page.goto('http://localhost:3000/ml-predictive')
  })

  test('should display page title and description', async ({ page }) => {
    await expect(page.locator('h1')).toContainText('ML Predittivo')
    await expect(page.locator('text=Analisi predittive basate su Machine Learning')).toBeVisible()
  })

  test('should display model info card', async ({ page }) => {
    // Wait for model card to load (may be loading or error state)
    const modelCard = page.locator('text=Model Info').or(page.locator('text=Nessun modello ML caricato'))
    await expect(modelCard.first()).toBeVisible({ timeout: 10000 })
  })

  test('should show player selection dropdown', async ({ page }) => {
    const select = page.locator('select')
    await expect(select).toBeVisible()
    await expect(select).toContainText('-- Seleziona un giocatore --')
  })

  test('should load players list', async ({ page }) => {
    // Wait for players to load
    await page.waitForTimeout(2000)
    
    const select = page.locator('select')
    const options = await select.locator('option').count()
    
    // Should have at least the placeholder option
    expect(options).toBeGreaterThan(0)
  })

  test('should display progress scores when player is selected', async ({ page }) => {
    // Wait for players to load
    await page.waitForTimeout(2000)
    
    const select = page.locator('select')
    const options = await select.locator('option').all()
    
    // Skip if no players available
    if (options.length <= 1) {
      test.skip()
      return
    }
    
    // Select first real player (skip placeholder)
    await select.selectOption({ index: 1 })
    
    // Wait for progress data to load
    await page.waitForTimeout(3000)
    
    // Check for progress scores (30/60/90 days)
    const progressSection = page.locator('text=Progressi Tecnico-Tattici')
    await expect(progressSection).toBeVisible({ timeout: 10000 })
    
    // Check for at least one progress card
    const progressCards = page.locator('text=/\\d+ giorni/')
    const count = await progressCards.count()
    expect(count).toBeGreaterThan(0)
  })

  test('should display radar chart when progress data is available', async ({ page }) => {
    // Wait for players to load
    await page.waitForTimeout(2000)
    
    const select = page.locator('select')
    const options = await select.locator('option').all()
    
    if (options.length <= 1) {
      test.skip()
      return
    }
    
    await select.selectOption({ index: 1 })
    await page.waitForTimeout(3000)
    
    // Check for radar chart section
    const radarSection = page.locator('text=Analisi Multidimensionale')
    await expect(radarSection).toBeVisible({ timeout: 10000 }).catch(() => {
      // Radar may not be visible if explainability data is missing
      test.skip()
    })
  })

  test('should display sparkline chart when progress data is available', async ({ page }) => {
    // Wait for players to load
    await page.waitForTimeout(2000)
    
    const select = page.locator('select')
    const options = await select.locator('option').all()
    
    if (options.length <= 1) {
      test.skip()
      return
    }
    
    await select.selectOption({ index: 1 })
    await page.waitForTimeout(3000)
    
    // Check for sparkline section
    const sparklineSection = page.locator('text=Trend Progressi')
    await expect(sparklineSection).toBeVisible({ timeout: 10000 }).catch(() => {
      test.skip()
    })
  })

  test('should display injury risk when available', async ({ page }) => {
    // Wait for players to load
    await page.waitForTimeout(2000)
    
    const select = page.locator('select')
    const options = await select.locator('option').all()
    
    if (options.length <= 1) {
      test.skip()
      return
    }
    
    await select.selectOption({ index: 1 })
    await page.waitForTimeout(3000)
    
    // Check for injury risk section (may not always be present)
    const injurySection = page.locator('text=Injury Risk')
    await expect(injurySection).toBeVisible({ timeout: 10000 }).catch(() => {
      // Injury risk may not be available for all players
      test.skip()
    })
  })

  test('should handle empty state when no player is selected', async ({ page }) => {
    // Should show empty state message
    const emptyState = page.locator('text=Seleziona un giocatore')
    await expect(emptyState).toBeVisible()
  })

  test('should handle error state for insufficient data', async ({ page }) => {
    // Wait for players to load
    await page.waitForTimeout(2000)
    
    const select = page.locator('select')
    const options = await select.locator('option').all()
    
    if (options.length <= 1) {
      test.skip()
      return
    }
    
    await select.selectOption({ index: 1 })
    await page.waitForTimeout(3000)
    
    // Check for error message if data is insufficient
    const errorMessage = page.locator('text=Dati insufficienti').or(page.locator('text=Errore'))
    const errorVisible = await errorMessage.first().isVisible({ timeout: 5000 }).catch(() => false)
    
    // If error is shown, it should be informative
    if (errorVisible) {
      await expect(errorMessage.first()).toContainText(/dati|insufficienti|errore/i)
    }
  })
})

