import { readFileSync, readdirSync, statSync } from 'node:fs'
import { join, relative } from 'node:path'

const root = process.cwd()

function sourceFiles(directory) {
  return readdirSync(directory).flatMap((name) => {
    const path = join(directory, name)
    if (name === 'node_modules' || name === '.next' || name.startsWith('.next.stale')) return []
    if (statSync(path).isDirectory()) return sourceFiles(path)
    return /\.(?:ts|tsx|js|jsx)$/.test(name) ? [path] : []
  })
}

const renderedFiles = [
  ...sourceFiles(join(root, 'app')),
  ...sourceFiles(join(root, 'components')),
]

const forbiddenOutputs = [
  /rischio\s*%/i,
  /rischio\s+(?:di\s+)?infortunio/i,
  /injury\s+risk/i,
  /risk\s+gauge/i,
  /rischio\s+sovraccarico/i,
]

const failures = []
for (const path of renderedFiles) {
  const source = readFileSync(path, 'utf8')
  for (const pattern of forbiddenOutputs) {
    if (pattern.test(source)) failures.push(`${relative(root, path)} contiene ${pattern}`)
  }
  if (/getPlayerReadiness\s*\(/.test(source)) {
    failures.push(`${relative(root, path)} usa ancora readiness legacy lato client`)
  }
  if (/Math\.round\([^)]*readiness|readiness[^\n;]*\*\s*100/i.test(source)) {
    failures.push(`${relative(root, path)} calcola un valore readiness nel browser`)
  }
}

const consumers = [
  'components/insights/InsightsReadinessPanel.tsx',
  'app/monitoring/page.tsx',
  'app/wellness/page.tsx',
  'app/athletes/[athleteId]/page.tsx',
  'app/players/[id]/page.tsx',
  'app/players/[id]/dashboard/page.tsx',
  'app/players/[id]/dashboard/page-enhanced.tsx',
  'app/players/[id]/progress/page.tsx',
  'components/metrics/PlayerMetricsSummaryCard.tsx',
  'components/wellness/HeatmapGrid.tsx',
]

for (const consumer of consumers) {
  if (!readFileSync(join(root, consumer), 'utf8').includes('AthleteReadinessSurface')) {
    failures.push(`${consumer} non usa la superficie readiness condivisa`)
  }
}

const surface = readFileSync(join(root, 'components/readiness/AthleteReadinessSurface.tsx'), 'utf8')
for (const marker of [
  'green', 'amber', 'red', 'baseline', 'insufficient_data',
  'Perché', 'Proiezione in validazione', 'daysRemaining',
  'Proiezione, non predizione certa', 'Nessun dato',
]) {
  if (!surface.includes(marker)) failures.push(`superficie readiness priva di: ${marker}`)
}
if (/phone|raw.?log/i.test(surface)) failures.push('la superficie readiness cita PII o log grezzi')

const chart = readFileSync(join(root, 'components/readiness/ForecastBandChart.tsx'), 'utf8')
for (const marker of ['polygon', 'point.lower', 'point.upper', 'role="img"']) {
  if (!chart.includes(marker)) failures.push(`grafico forecast privo di: ${marker}`)
}

if (failures.length) {
  console.error(failures.join('\n'))
  process.exit(1)
}

console.log(`readiness UI gate: OK (${renderedFiles.length} file scansionati, ${consumers.length} consumer verificati)`)
