import fs from 'node:fs'
import path from 'node:path'

const root = process.cwd()
const read = (relativePath) => fs.readFileSync(path.join(root, relativePath), 'utf8')
const questionnairePage = read('app/questionnaires/page.tsx')
const nav = read('components/Navbar.tsx')
const home = read('app/page.tsx')
const assistant = read('components/insights/AnchoredAssistant.tsx')

const failures = []
const requireText = (source, needle, message) => {
  if (!source.includes(needle)) failures.push(message)
}
const forbidText = (source, needle, message) => {
  if (source.includes(needle)) failures.push(message)
}

requireText(questionnairePage, "getDispatchSummary(team.id, '7d')", 'dispatch summary is not loaded from Contract 4')
requireText(questionnairePage, 'nessun invio ancora', 'honest no-dispatch state is missing')
requireText(questionnairePage, "style: 'percent'", 'response rate is not rendered as the server-provided ratio')
forbidText(questionnairePage, 'whatsapp_dispatch_log', 'raw dispatch log leaked into the frontend')
forbidText(questionnairePage, 'q.items.length *', 'questionnaire response count is fabricated in the browser')

requireText(home, '>Insights</h1>', 'the four insight surfaces are not presented as one section')
requireText(home, '<InsightsReadinessPanel />', 'honest readiness was not folded into Insights')
requireText(home, '<AnchoredAssistant teamId={team.id} />', 'anchored assistant was not folded into Insights')
requireText(home, 'Alert e consigli emergono qui solo quando superano il gate.', 'alerts/advice gate is not explicit')

forbidText(nav, "path: '/alerts'", 'Alerts still competes as a primary navigation item')
forbidText(nav, "path: '/monitoring'", 'Advice still competes as a primary navigation item')
forbidText(nav, "path: '/ml-predictive'", 'ML predictive still competes as a primary navigation item')
requireText(nav, '<details', 'navigation groups are not foldable')

requireText(assistant, 'answer.answer', 'assistant does not render the server answer directly')
forbidText(assistant, 'response_rate', 'assistant performs unrelated client-side inference')

if (failures.length > 0) {
  console.error(failures.map((failure) => `- ${failure}`).join('\n'))
  process.exit(1)
}

console.log('Phase 4 UI gate: OK')
