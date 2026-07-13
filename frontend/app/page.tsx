'use client'

import Link from 'next/link'
import { useEffect, useMemo, useState } from 'react'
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
import { getTodayAlerts } from '@/lib/api/alerts'
import { fetchPlayers as fetchPlayersAPI } from '@/lib/api/players'
import { fetchTeams } from '@/lib/api/teams'
import type { Player } from '@/types/player'
import type { TodayAlert } from '@/types/alerts'

const quickActions = [
  { label: 'Nuovo atleta', href: '/players/new', icon: <Users size={14} /> },
  { label: 'Nuova sessione', href: '/sessions/new', icon: <Activity size={14} /> },
  { label: 'Check wellness', href: '/wellness/new', icon: <Heart size={14} /> },
  { label: 'Nuovo report', href: '/report', icon: <Plus size={14} /> },
]

function alertTone(level: TodayAlert['level']) {
  if (level === 'critical') return 'var(--ng-status-danger-accent)'
  if (level === 'warning') return 'var(--ng-status-caution-accent)'
  return 'var(--ng-status-info-accent)'
}

export default function HomePage() {
  const [players, setPlayers] = useState<Player[]>([])
  const [teamsCount, setTeamsCount] = useState(0)
  const [alerts, setAlerts] = useState<TodayAlert[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const loadDashboard = async () => {
      try {
        setLoading(true)
        setError(null)

        const [playersData, teamsData, alertsData] = await Promise.all([
          fetchPlayersAPI(),
          fetchTeams(),
          getTodayAlerts(false),
        ])

        setPlayers(playersData)
        setTeamsCount(teamsData.length)
        setAlerts(alertsData.alerts || [])
      } catch (loadError) {
        setPlayers([])
        setTeamsCount(0)
        setAlerts([])
        setError(loadError instanceof Error ? loadError.message : 'Errore nel caricamento dashboard')
      } finally {
        setLoading(false)
      }
    }

    void loadDashboard()
  }, [])

  const date = new Intl.DateTimeFormat('it-IT', {
    weekday: 'long',
    day: '2-digit',
    month: 'long',
    year: 'numeric',
  }).format(new Date())

  const activePlayers = players.filter((player) => player.is_active !== false).length
  const injuredPlayers = players.filter((player) => player.is_injured).length

  const kpis = useMemo(
    () => [
      { label: 'Atleti attivi', value: String(activePlayers) },
      { label: 'Roster totale', value: String(players.length) },
      { label: 'Squadre', value: String(teamsCount) },
      { label: 'Alert aperti', value: String(alerts.length) },
    ],
    [activePlayers, alerts.length, players.length, teamsCount],
  )

  const modules = useMemo(
    () => [
      {
        name: 'Giocatori',
        description: 'Roster, availability e profili atleta centralizzati.',
        stat: `${players.length} atleti`,
        href: '/players',
        accent: 'var(--info-700)',
        tint: 'var(--ng-status-info-bg)',
        icon: <Users size={18} />,
      },
      {
        name: 'Sessioni',
        description: 'Programma allenamenti, partite e carichi di lavoro.',
        stat: 'Apri modulo',
        href: '/sessions',
        accent: 'var(--risk-moderate-600)',
        tint: 'var(--ng-status-caution-bg)',
        icon: <Activity size={18} />,
      },
      {
        name: 'Wellness',
        description: 'Readiness, sonno, stress e heatmap salute squadra.',
        stat: `${injuredPlayers} infortunati`,
        href: '/wellness',
        accent: 'var(--risk-high-600)',
        tint: 'var(--ng-status-danger-bg)',
        icon: <Heart size={18} />,
      },
      {
        name: 'ML Predittivo',
        description: 'Rischio overload, explainability e monitoraggio trend.',
        stat: 'Apri modulo',
        href: '/ml-predictive',
        accent: 'var(--color-primary)',
        tint: 'var(--color-primary-50)',
        icon: <Brain size={18} />,
        badge: 'AI',
      },
      {
        name: 'Video Analysis',
        description: 'Upload, tracking, heatmap ed eventi clip in workflow unico.',
        stat: 'Apri modulo',
        href: '/video-analysis',
        accent: 'var(--risk-low-700)',
        tint: 'var(--ng-status-optimal-bg)',
        icon: <Video size={18} />,
      },
      {
        name: 'Report',
        description: 'PDF atleta, squadra e panoramiche settimanali staff.',
        stat: 'Apri modulo',
        href: '/report',
        accent: 'var(--color-primary-800)',
        tint: 'var(--color-primary-50)',
        icon: <FileBarChart2 size={18} />,
      },
    ],
    [injuredPlayers, players.length],
  )

  return (
    <div className="ng-page" style={{ maxWidth: 1200 }}>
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
        <Link href="/alerts" className="ng-btn ng-btn-danger">
          <AlertTriangle size={15} />
          Alert attivi
          <span className="ng-pill ng-status-danger-pill">{alerts.length}</span>
        </Link>
      </header>

      {error ? (
        <div className="ng-card ng-auth-error" style={{ marginBottom: 20 }}>
          Dashboard non disponibile: {error}
        </div>
      ) : null}

      {loading ? (
        <div className="ng-card" style={{ padding: 24, color: 'var(--color-text-muted)' }}>
          Caricamento dashboard...
        </div>
      ) : null}

      {!loading && !error ? (
        <>
          <section className="ng-grid-kpi" style={{ marginBottom: 24 }}>
            {kpis.map((kpi) => (
              <article
                key={kpi.label}
                style={{
                  background: 'var(--ng-gray-100)',
                  borderRadius: 8,
                  padding: '12px 14px',
                }}
              >
                <div className="section-label" style={{ marginBottom: 5 }}>
                  {kpi.label}
                </div>
                <div className="ng-mono" style={{ fontSize: 'clamp(20px, 4vw, 24px)', fontWeight: 600, color: 'var(--ng-gray-900)' }}>
                  {kpi.value}
                </div>
              </article>
            ))}
          </section>

          <section style={{ marginBottom: 24 }}>
            <div className="section-label" style={{ marginBottom: 12 }}>
              Azioni rapide
            </div>
            <div className="ng-quick-actions">
              {quickActions.map((action) => (
                <Link key={action.href} href={action.href} className="ng-btn">
                  {action.icon}
                  {action.label}
                </Link>
              ))}
            </div>
          </section>

          <section className="ng-dashboard-main">
            <div>
              <div className="section-label" style={{ marginBottom: 12 }}>
                Moduli
              </div>
              <div className="ng-grid-modules">
                {modules.map((module) => (
                  <Link key={module.name} href={module.href} style={{ textDecoration: 'none' }}>
                    <article
                      style={{
                        background: 'var(--color-surface)',
                        border: 'var(--ng-border)',
                        borderTop: `2px solid ${module.accent}`,
                        borderRadius: 12,
                        padding: 16,
                        minHeight: 120,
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
                        {module.badge ? <span className="ng-pill ng-status-info-pill">{module.badge}</span> : null}
                      </div>
                      <div style={{ marginTop: 14, fontSize: 13, fontWeight: 600, color: 'var(--ng-gray-900)' }}>{module.name}</div>
                      <p className="ng-module-card-desc" style={{ margin: '8px 0 0', fontSize: 11, lineHeight: 1.4, color: 'var(--ng-gray-400)' }}>{module.description}</p>
                      <div style={{ marginTop: 16, fontSize: 11, fontWeight: 600, color: module.accent }}>{module.stat}</div>
                    </article>
                  </Link>
                ))}
              </div>
            </div>

            <aside className="ng-card" style={{ overflow: 'hidden' }}>
              <div
                style={{
                  padding: '14px 16px',
                  borderBottom: 'var(--ng-border)',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  gap: 12,
                }}
              >
                <div style={{ fontSize: 13, fontWeight: 600, color: 'var(--ng-gray-900)' }}>Alert staff</div>
                <span className="ng-pill ng-status-danger-pill">{alerts.length} aperti</span>
              </div>
              <div>
                {alerts.length === 0 ? (
                  <div style={{ padding: 16, fontSize: 12, color: 'var(--color-text-muted)' }}>Nessun alert aperto oggi.</div>
                ) : (
                  alerts.slice(0, 5).map((alert) => (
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
                          <circle cx="5" cy="5" r="5" fill={alertTone(alert.level)} />
                        </svg>
                        <div>
                          <div style={{ fontSize: 12, fontWeight: 600, color: 'var(--ng-gray-900)' }}>{alert.player_name}</div>
                          <div style={{ marginTop: 2, fontSize: 10, color: 'var(--ng-gray-400)' }}>{alert.role}</div>
                          <p style={{ margin: '6px 0 0', fontSize: 11, lineHeight: 1.45, color: 'var(--ng-gray-600)' }}>{alert.message}</p>
                        </div>
                      </div>
                    </article>
                  ))
                )}
              </div>
              <div style={{ padding: 14 }}>
                <Link href="/alerts" className="ng-btn ng-btn-ghost-green" style={{ width: '100%', justifyContent: 'center' }}>
                  Vedi tutti gli alert
                </Link>
              </div>
            </aside>
          </section>
        </>
      ) : null}
    </div>
  )
}
