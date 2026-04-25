'use client'

import Link from 'next/link'
import { useMemo, useState } from 'react'

type AlertLevel = 'danger' | 'caution' | 'info'

type AlertItem = {
  id: string
  playerId: string
  player: string
  team: string
  timestamp: string
  message: string
  recommendation?: string
  level: AlertLevel
  read: boolean
}

const mockAlerts: AlertItem[] = [
  {
    id: 'a1',
    playerId: '1',
    player: 'Luca Bianchi',
    team: 'Prima Squadra',
    timestamp: '08:24',
    message: 'ACWR 1.7 — carico eccessivo, considera riposo attivo',
    recommendation: 'Ridurre volume ad alta intensita e rivalutare readiness domani mattina.',
    level: 'danger',
    read: false,
  },
  {
    id: 'a2',
    playerId: '2',
    player: 'Marco Serra',
    team: 'U19',
    timestamp: '07:58',
    message: 'Sonno < 6h nelle ultime 48h, monitorare stress percepito',
    level: 'caution',
    read: false,
  },
  {
    id: 'a3',
    playerId: '3',
    player: 'Andrea Neri',
    team: 'Prima Squadra',
    timestamp: '06:41',
    message: 'Questionario wellness non completato entro la finestra prevista',
    level: 'info',
    read: true,
  },
]

const levelConfig: Record<AlertLevel, { border: string; bg: string; text: string }> = {
  danger: { border: '#E24B4A', bg: '#FCEBEB', text: '#791F1F' },
  caution: { border: '#EF9F27', bg: '#FAEEDA', text: '#633806' },
  info: { border: '#378ADD', bg: '#E6F1FB', text: '#0C447C' },
}

export default function AlertsPage() {
  const [alerts, setAlerts] = useState(mockAlerts)
  const [levelFilter, setLevelFilter] = useState<'all' | AlertLevel>('all')
  const [teamFilter, setTeamFilter] = useState('all')
  const [showRead, setShowRead] = useState(false)

  const filtered = useMemo(() => {
    return alerts.filter((alert) => {
      const matchesLevel = levelFilter === 'all' || alert.level === levelFilter
      const matchesTeam = teamFilter === 'all' || alert.team === teamFilter
      return matchesLevel && matchesTeam
    })
  }, [alerts, levelFilter, teamFilter])

  const unread = filtered.filter((alert) => !alert.read)
  const read = filtered.filter((alert) => alert.read)

  const markAllRead = () => {
    setAlerts((current) => current.map((alert) => ({ ...alert, read: true })))
  }

  const toggleRead = (id: string) => {
    setAlerts((current) => current.map((alert) => (alert.id === id ? { ...alert, read: !alert.read } : alert)))
  }

  const renderAlert = (alert: AlertItem, faded = false) => {
    const config = levelConfig[alert.level]
    const initials = alert.player
      .split(' ')
      .map((part) => part[0])
      .join('')
      .slice(0, 2)
      .toUpperCase()

    return (
      <article
        key={alert.id}
        style={{
          background: '#fff',
          borderLeft: `3px solid ${config.border}`,
          borderRadius: '0 12px 12px 0',
          padding: '14px 16px',
          display: 'flex',
          gap: 14,
          alignItems: 'flex-start',
          opacity: faded ? 0.6 : 1,
        }}
      >
        <div
          style={{
            width: 36,
            height: 36,
            borderRadius: '50%',
            background: config.bg,
            color: config.text,
            display: 'inline-flex',
            alignItems: 'center',
            justifyContent: 'center',
            fontSize: 11,
            fontWeight: 700,
            flex: '0 0 auto',
          }}
        >
          {initials}
        </div>
        <div style={{ flex: 1, minWidth: 0 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
            <span style={{ fontSize: 13, fontWeight: 600, color: 'var(--ng-gray-900)' }}>{alert.player}</span>
            <span className="ng-pill" style={{ background: config.bg, color: config.text, border: `0.5px solid ${config.border}` }}>{alert.team}</span>
            <span className="ng-mono" style={{ fontSize: 11, color: 'var(--ng-gray-400)' }}>{alert.timestamp}</span>
          </div>
          <div style={{ marginTop: 6, fontSize: 13, color: 'var(--ng-gray-600)' }}>{alert.message}</div>
          {alert.level === 'danger' && alert.recommendation ? (
            <div style={{ marginTop: 6, fontSize: 11, color: 'var(--ng-gray-600)', fontStyle: 'italic' }}>{alert.recommendation}</div>
          ) : null}
        </div>
        <div style={{ display: 'grid', gap: 10 }}>
          <Link href={`/players/${alert.playerId}/dashboard`} className="ng-btn" style={{ height: 30, padding: '0 10px', textDecoration: 'none' }}>
            Apri Athlete 360 →
          </Link>
          <label style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 11, color: 'var(--ng-gray-600)' }}>
            <input type="checkbox" checked={alert.read} onChange={() => toggleRead(alert.id)} />
            Letto
          </label>
        </div>
      </article>
    )
  }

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
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <h1 className="page-title">Alerts</h1>
          <span className="ng-pill ng-status-danger-pill ng-alert-pulse">{alerts.filter((alert) => !alert.read).length}</span>
        </div>
        <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
          <select className="ng-select" value={levelFilter} onChange={(event) => setLevelFilter(event.target.value as 'all' | AlertLevel)} style={{ width: 150 }}>
            <option value="all">Tutti</option>
            <option value="danger">Rischio</option>
            <option value="caution">Attenzione</option>
            <option value="info">Info</option>
          </select>
          <select className="ng-select" value={teamFilter} onChange={(event) => setTeamFilter(event.target.value)} style={{ width: 170 }}>
            <option value="all">Tutte le squadre</option>
            <option value="Prima Squadra">Prima Squadra</option>
            <option value="U19">U19</option>
          </select>
          <button type="button" className="ng-btn" onClick={markAllRead}>
            Segna tutti letti
          </button>
        </div>
      </header>

      {unread.length > 0 ? (
        <section
          style={{
            marginBottom: 24,
            background: '#FCEBEB',
            borderRadius: 12,
            padding: 14,
          }}
        >
          <div className="section-label" style={{ marginBottom: 12, color: 'var(--ng-red-800)' }}>
            NON LETTI · {unread.length}
          </div>
          <div style={{ display: 'grid', gap: 12 }}>
            {unread.map((alert) => renderAlert(alert))}
          </div>
        </section>
      ) : null}

      <section>
        <button type="button" onClick={() => setShowRead((current) => !current)} className="ng-btn" style={{ marginBottom: 12 }}>
          {showRead ? 'Nascondi letti' : 'Mostra letti'}
        </button>
        {showRead ? (
          <div>
            <div className="section-label" style={{ marginBottom: 12 }}>
              LETTI · {read.length}
            </div>
            <div style={{ display: 'grid', gap: 12 }}>{read.map((alert) => renderAlert(alert, true))}</div>
          </div>
        ) : null}
      </section>
    </div>
  )
}
