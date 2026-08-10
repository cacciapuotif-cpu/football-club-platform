import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'

const root = resolve(process.cwd())
const componentPath = resolve(root, 'components/baseline/BaselineMetricGroup.tsx')
const wellnessPath = resolve(root, 'app/wellness/page.tsx')
const sessionsPath = resolve(root, 'app/sessions/page.tsx')
const sessionDetailPath = resolve(root, 'app/sessions/[id]/page.tsx')

const component = readFileSync(componentPath, 'utf8')
const wellness = readFileSync(wellnessPath, 'utf8')
const sessions = readFileSync(sessionsPath, 'utf8')
const sessionDetail = readFileSync(sessionDetailPath, 'utf8')

const failures = []
const requireText = (source, pattern, message) => {
  if (!pattern.test(source)) failures.push(message)
}
const forbidText = (source, pattern, message) => {
  if (pattern.test(source)) failures.push(message)
}

requireText(component, /Sotto il suo normale/, 'missing below coach label')
requireText(component, /Entro il suo normale/, 'missing within coach label')
requireText(component, /Sopra il suo normale/, 'missing above coach label')
requireText(component, /Baseline in costruzione/, 'missing cold-start state')
requireText(component, /Nessun dato/, 'missing no-data state')
requireText(component, /<details/, 'absolute value is not behind progressive disclosure')
requireText(component, /Valore registrato/, 'absolute value is unavailable in the drill-down')
requireText(component, /DirectionIcon aria-hidden/, 'relative state is missing its icon')
forbidText(component, /metric\.z|\.z\s*[<)=]/, 'frontend must not read or render z-scores')
forbidText(component, /baseline_(mean|sd)\s*[+*/-]/, 'frontend must not calculate a baseline')

requireText(wellness, /<BaselineMetricGroup[\s\S]*family="wellness"/, 'Wellness does not use the shared baseline component')
requireText(sessionDetail, /<BaselineMetricGroup[\s\S]*family="session"/, 'Session detail does not use the shared baseline component')
forbidText(wellness, /row\.(sleep|load)\b/, 'Wellness still renders a raw metric alone')
forbidText(sessionDetail, /participant\.(load|rpe)\b/, 'Session detail still renders a raw athlete metric alone')
forbidText(sessions, /session\.(load|rpe_avg)\s*!=|Math\.round\(session\.load/, 'Session list still renders an isolated raw load')

if (failures.length) {
  console.error(`Baseline UI gate failed:\n- ${failures.join('\n- ')}`)
  process.exit(1)
}

console.log('Baseline UI gate passed: one render-only component, honest states, no client baseline calculations.')
