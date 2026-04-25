import Link from 'next/link'
import {
  Activity,
  AlertTriangle,
  Brain,
  CalendarDays,
  FileBarChart2,
  Heart,
  Plus,
  Users,
  Video,
} from 'lucide-react'

const kpis = [
  { label: 'Atleti attivi', value: '68', delta: '+3', positive: true },
  { label: 'Sessioni/sett', value: '14', delta: '+2', positive: true },
  { label: 'Compliance', value: '78%', delta: '-4%', positive: false },
  { label: 'Injury risk', value: '3', delta: '+1', positive: false },
]

const quickActions = [
  { label: 'Nuovo atleta', href: '/players/new', icon: <Users size={14} /> },
  { label: 'Nuova sessione', href: '/sessions/new', icon: <Activity size={14} /> },
  { label: 'Check wellness', href: '/wellness/new', icon: <Heart size={14} /> },
  { label: 'Nuovo report', href: '/report', icon: <Plus size={14} /> },
]

const modules = [
  {
    name: 'Giocatori',
    description: 'Roster, availability e profili atleta centralizzati.',
    stat: '68 attivi',
    href: '/players',
    accent: '#3B6D11',
    tint: 'rgba(59,109,17,0.12)',
    icon: <Users size={18} />,
  },
  {
    name: 'Sessioni',
    description: 'Programma allenamenti, partite e carichi di lavoro.',
    stat: '14 in settimana',
    href: '/sessions',
    accent: '#185FA5',
    tint: 'rgba(24,95,165,0.12)',
    icon: <Activity size={18} />,
  },
  {
    name: 'Wellness',
    description: 'Readiness, sonno, stress e heatmap salute squadra.',
    stat: '78% compliance',
    href: '/wellness',
    accent: '#A32D2D',
    tint: 'rgba(163,45,45,0.12)',
    icon: <Heart size={18} />,
  },
  {
    name: 'ML Predittivo',
    description: 'Rischio overload, explainability e monitoraggio trend.',
    stat: 'MAE 0.770',
    href: '/ml-predictive',
    accent: '#3B6D11',
    tint: 'rgba(59,109,17,0.12)',
    icon: <Brain size={18} />,
    badge: 'AI',
  },
  {
    name: 'Video Analysis',
    description: 'Upload, tracking, heatmap ed eventi clip in workflow unico.',
    stat: '12 video',
    href: '/video-analysis',
    accent: '#0F6E56',
    tint: 'rgba(15,110,86,0.12)',
    icon: <Video size={18} />,
  },
  {
    name: 'Report',
    description: 'PDF atleta, squadra e panoramiche settimanali staff.',
    stat: '6 template',
    href: '/report',
    accent: '#534AB7',
    tint: 'rgba(83,74,183,0.12)',
    icon: <FileBarChart2 size={18} />,
  },
]

const alerts = [
  {
    id: '1',
    player: 'Luca Bianchi',
    team: 'Prima Squadra',
    message: 'ACWR 1.7, considerare riduzione del carico nella seduta di domani.',
    tone: '#E24B4A',
  },
  {
    id: '2',
    player: 'Marco Serra',
    team: 'U19',
    message: 'Wellness in calo da 3 giorni, verificare sonno e DOMS.',
    tone: '#EF9F27',
  },
  {
    id: '3',
    player: 'Andrea Neri',
    team: 'Prima Squadra',
    message: 'Questionario giornaliero non completato entro le 09:30.',
    tone: '#378ADD',
  },
]

export default function HomePage() {
  const date = new Intl.DateTimeFormat('it-IT', {
    weekday: 'long',
    day: '2-digit',
    month: 'long',
    year: 'numeric',
  }).format(new Date())

  return (
    <div className="ng-page" style={{ maxWidth: 1200, padding: '28px 32px' }}>
      <header
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'flex-start',
          gap: 16,
          flexWrap: 'wrap',
          marginBottom: 24,
        }}
      >
        <div>
          <h1 className="page-title">Dashboard</h1>
          <p style={{ marginTop: 6, fontSize: 12, color: 'var(--ng-gray-400)', textTransform: 'capitalize' }}>
            <CalendarDays size={14} style={{ verticalAlign: 'middle', marginRight: 6 }} />
            {date}
          </p>
        </div>
        <Link href="/alerts" className="ng-btn ng-btn-danger ng-alert-pulse">
          <AlertTriangle size={15} />
          Alert attivi
          <span className="ng-pill ng-status-danger-pill">3</span>
        </Link>
      </header>

      <section className="ng-grid-4" style={{ marginBottom: 24 }}>
        {kpis.map((kpi) => (
          <article
            key={kpi.label}
            style={{
              background: 'var(--ng-gray-100)',
              borderRadius: 8,
              padding: '14px 16px',
            }}
          >
            <div className="section-label" style={{ marginBottom: 5 }}>
              {kpi.label}
            </div>
            <div className="ng-mono" style={{ fontSize: 24, fontWeight: 600, color: 'var(--ng-gray-900)' }}>
              {kpi.value}
            </div>
            <div
              style={{
                marginTop: 8,
                fontSize: 11,
                fontWeight: 600,
                color: kpi.positive ? 'var(--ng-green-600)' : 'var(--ng-red-600)',
              }}
            >
              {kpi.delta}
            </div>
          </article>
        ))}
      </section>

      <section style={{ marginBottom: 24 }}>
        <div className="section-label" style={{ marginBottom: 12 }}>
          Azioni rapide
        </div>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 12 }}>
          {quickActions.map((action) => (
            <Link key={action.href} href={action.href} className="ng-btn">
              {action.icon}
              {action.label}
            </Link>
          ))}
        </div>
      </section>

      <section
        style={{
          display: 'grid',
          gridTemplateColumns: 'minmax(0, 1fr) 300px',
          gap: 24,
          alignItems: 'start',
        }}
      >
        <div>
          <div className="section-label" style={{ marginBottom: 12 }}>
            Moduli
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, minmax(0, 1fr))', gap: 12 }}>
            {modules.map((module) => (
              <Link key={module.name} href={module.href} style={{ textDecoration: 'none' }}>
                <article
                  style={{
                    background: '#fff',
                    border: '0.5px solid var(--ng-gray-200)',
                    borderTop: `2px solid ${module.accent}`,
                    borderRadius: 12,
                    padding: 16,
                    minHeight: 164,
                    cursor: 'pointer',
                    transition: 'transform 0.12s ease, box-shadow 0.12s ease',
                  }}
                  className="ng-dashboard-module"
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 12 }}>
                    <div
                      style={{
                        width: 36,
                        height: 36,
                        borderRadius: 8,
                        background: module.tint,
                        color: module.accent,
                        display: 'inline-flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                      }}
                    >
                      {module.icon}
                    </div>
                    {module.badge ? (
                      <span
                        style={{
                          borderRadius: 4,
                          background: 'var(--ng-green-600)',
                          color: 'var(--ng-green-50)',
                          fontSize: 9,
                          fontWeight: 700,
                          padding: '2px 6px',
                        }}
                      >
                        {module.badge}
                      </span>
                    ) : null}
                  </div>
                  <div style={{ marginTop: 14, fontSize: 13, fontWeight: 600, color: 'var(--ng-gray-900)' }}>{module.name}</div>
                  <p style={{ margin: '8px 0 0', fontSize: 11, lineHeight: 1.4, color: 'var(--ng-gray-400)' }}>{module.description}</p>
                  <div style={{ marginTop: 16, fontSize: 11, fontWeight: 600, color: module.accent }}>{module.stat}</div>
                </article>
              </Link>
            ))}
          </div>
        </div>

        <aside
          style={{
            background: '#fff',
            border: '0.5px solid var(--ng-gray-200)',
            borderRadius: 12,
            overflow: 'hidden',
          }}
        >
          <div
            style={{
              padding: '14px 16px',
              borderBottom: '0.5px solid var(--ng-gray-200)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              gap: 12,
            }}
          >
            <div style={{ fontSize: 13, fontWeight: 600, color: 'var(--ng-gray-900)' }}>Alert staff</div>
            <span className="ng-pill ng-status-danger-pill">3 nuovi</span>
          </div>
          <div>
            {alerts.map((alert) => (
              <article
                key={alert.id}
                style={{
                  padding: '10px 14px',
                  borderBottom: '0.5px solid var(--ng-gray-100)',
                }}
                className="ng-alert-list-item"
              >
                <div style={{ display: 'flex', alignItems: 'flex-start', gap: 10 }}>
                  <svg width="10" height="10" viewBox="0 0 10 10" aria-hidden="true" style={{ marginTop: 4, flex: '0 0 auto' }}>
                    <circle cx="5" cy="5" r="5" fill={alert.tone} />
                  </svg>
                  <div>
                    <div style={{ fontSize: 12, fontWeight: 600, color: 'var(--ng-gray-900)' }}>{alert.player}</div>
                    <div style={{ marginTop: 2, fontSize: 10, color: 'var(--ng-gray-400)' }}>{alert.team}</div>
                    <p style={{ margin: '6px 0 0', fontSize: 11, lineHeight: 1.45, color: 'var(--ng-gray-600)' }}>{alert.message}</p>
                  </div>
                </div>
              </article>
            ))}
          </div>
          <div style={{ padding: 14 }}>
            <Link href="/alerts" className="ng-btn ng-btn-ghost-green" style={{ width: '100%', justifyContent: 'center' }}>
              Vedi tutti gli alert →
            </Link>
          </div>
        </aside>
      </section>
    </div>
  )
}
