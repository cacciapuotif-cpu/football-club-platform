import { colors } from '../theme/tokens'

export type MobileModuleStatus = 'native' | 'slot'

export type PlatformModule = {
  slug: string
  title: string
  subtitle: string
  webRoute: string
  status: MobileModuleStatus
  accent: string
  tint: string
  summary: string
  mobileRoute?: string
}

export const platformModules: PlatformModule[] = [
  {
    slug: 'giocatori',
    title: 'Giocatori',
    subtitle: 'Roster, profili e stato atleta',
    webRoute: '/players',
    status: 'native',
    accent: colors.green[600],
    tint: colors.green[50],
    summary: 'Elenco mobile con readiness, alert attivi e dettaglio atleta.',
    mobileRoute: '/players',
  },
  {
    slug: 'sessioni',
    title: 'Sessioni',
    subtitle: 'Allenamenti, partite e carichi',
    webRoute: '/sessions',
    status: 'slot',
    accent: '#185FA5',
    tint: '#E8F1FB',
    summary: 'Porting del calendario operativo e delle sedute staff.',
  },
  {
    slug: 'wellness',
    title: 'Wellness',
    subtitle: 'Check-in, sonno, stress e readiness',
    webRoute: '/wellness',
    status: 'native',
    accent: colors.red[600],
    tint: colors.red[50],
    summary: 'Check-in rapido mobile con persistenza reale verso backend.',
    mobileRoute: '/check-in',
  },
  {
    slug: 'squadre',
    title: 'Squadre',
    subtitle: 'Struttura team e stagioni',
    webRoute: '/teams',
    status: 'native',
    accent: colors.amber[400],
    tint: colors.amber[50],
    summary: 'Lista squadre con categoria, stagione e giocatori attivi.',
    mobileRoute: '/teams',
  },
  {
    slug: 'alert',
    title: 'Alert',
    subtitle: 'Inbox rischio e follow-up',
    webRoute: '/alerts',
    status: 'native',
    accent: colors.red[400],
    tint: colors.red[50],
    summary: 'Alert giornalieri e criticita giocatori in formato mobile.',
    mobileRoute: '/alerts',
  },
  {
    slug: 'questionari',
    title: 'Questionari',
    subtitle: 'Distribuzione e raccolta compilazioni',
    webRoute: '/questionnaires',
    status: 'slot',
    accent: '#534AB7',
    tint: '#EFEDFB',
    summary: 'Slot per questionari assegnati, link pubblici e completamento.',
  },
  {
    slug: 'report',
    title: 'Report',
    subtitle: 'Output staff e PDF operativi',
    webRoute: '/report',
    status: 'slot',
    accent: '#27500A',
    tint: '#EAF3DE',
    summary: 'Slot per report atleta, squadra e riepiloghi settimanali.',
  },
  {
    slug: 'video-analysis',
    title: 'Video Analysis',
    subtitle: 'Clip, tracking e revisione',
    webRoute: '/video-analysis',
    status: 'slot',
    accent: '#0F6E56',
    tint: '#E7F4F0',
    summary: 'Slot per pipeline video, clipping e annotazioni staff.',
  },
  {
    slug: 'ml-predittivo',
    title: 'ML Predittivo',
    subtitle: 'Rischi, trend e insight',
    webRoute: '/ml-predictive',
    status: 'slot',
    accent: '#3B6D11',
    tint: '#EAF3DE',
    summary: 'Slot per overload, readiness ML e spiegazioni modello.',
  },
  {
    slug: 'data-hub',
    title: 'Data Hub',
    subtitle: 'Import CSV e job dati',
    webRoute: '/data-hub',
    status: 'slot',
    accent: '#5F5E5A',
    tint: '#F1EFE8',
    summary: 'Slot di monitoraggio ingestione dati e importazioni.',
  },
  {
    slug: 'sync-monitoring',
    title: 'Sync Monitoring',
    subtitle: 'Stato sincronizzazioni',
    webRoute: '/sync-monitoring',
    status: 'slot',
    accent: '#888780',
    tint: '#F1EFE8',
    summary: 'Slot per controllare sync backend e salute pipeline.',
  },
]

export const platformModuleMap = Object.fromEntries(
  platformModules.map((module) => [module.slug, module])
) as Record<string, PlatformModule>
