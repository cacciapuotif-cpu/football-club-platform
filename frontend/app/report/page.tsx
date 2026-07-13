'use client'

import { useEffect, useMemo, useState } from 'react'
import { FileBarChart2, Shield, UserRound } from 'lucide-react'
import type { PlayerSummary as Player } from '@/types/player'
import { API_URL } from '@/lib/api'

import { getAccessToken } from '@/lib/auth/session'
type ReportType = 'athlete' | 'team' | 'weekly'

const reportTypeConfig: Record<ReportType, { title: string; accent: string; description: string }> = {
  athlete: { title: 'Atleta', accent: '#534AB7', description: 'PDF individuale con wellness, ML e sessioni atleta.' },
  team: { title: 'Squadra', accent: '#3B6D11', description: 'Panoramica roster, readiness medio e alert squadra.' },
  weekly: { title: 'Weekly', accent: '#185FA5', description: 'Riepilogo settimanale per staff tecnico e medico.' },
}

const mockReports = [
  { id: 'r1', name: 'Report Bianchi', type: 'athlete', period: '01 Apr - 24 Apr', createdAt: '2026-04-24', badge: 'Atleta' },
  { id: 'r2', name: 'Weekly Prima Squadra', type: 'weekly', period: 'Settimana 16', createdAt: '2026-04-22', badge: 'Weekly' },
  { id: 'r3', name: 'Roster Wellness U19', type: 'team', period: 'Aprile 2026', createdAt: '2026-04-20', badge: 'Squadra' },
]

const mockPlayers: Player[] = [
  { id: '1', first_name: 'Luca', last_name: 'Bianchi', role_primary: 'MF', jersey_number: 8, is_active: true },
  { id: '2', first_name: 'Marco', last_name: 'Serra', role_primary: 'DF', jersey_number: 4, is_active: true },
  { id: '3', first_name: 'Andrea', last_name: 'Neri', role_primary: 'FW', jersey_number: 9, is_active: true },
]

export default function ReportPage() {
  const [players, setPlayers] = useState<Player[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [reportType, setReportType] = useState<ReportType>('athlete')
  const [selectedEntity, setSelectedEntity] = useState('')
  const [from, setFrom] = useState('')
  const [to, setTo] = useState('')
  const [sections, setSections] = useState<string[]>(['Wellness', 'ML predictions', 'Sessioni'])

  useEffect(() => {
    const loadPlayers = async () => {
      try {
        setLoading(true)
        const token = typeof window !== 'undefined' ? getAccessToken() : null
        const headers: HeadersInit = { 'Content-Type': 'application/json' }
        if (process.env.NEXT_PUBLIC_SKIP_AUTH !== 'true' && token) {
          headers['Authorization'] = `Bearer ${token}`
        }
        const response = await fetch(`${API_URL}/players`, { headers })
        if (!response.ok) {
          throw new Error('Errore nel caricamento dei giocatori')
        }
        const payload = await response.json()
        setPlayers(payload)
        if (payload[0]?.id) {
          setSelectedEntity(payload[0].id)
        }
      } catch (loadError) {
        setPlayers(mockPlayers)
        setSelectedEntity(mockPlayers[0]?.id || '')
        setError(loadError instanceof Error ? `${loadError.message}. Uso dataset demo.` : 'Errore sconosciuto. Uso dataset demo.')
      } finally {
        setLoading(false)
      }
    }
    void loadPlayers()
  }, [])

  const entities = useMemo(() => {
    if (reportType === 'team') {
      return [
        { value: 'Prima Squadra', label: 'Prima Squadra' },
        { value: 'U19', label: 'U19' },
        { value: 'U17', label: 'U17' },
      ]
    }
    return players.map((player) => ({
      value: player.id,
      label: `${player.first_name} ${player.last_name}`,
    }))
  }, [players, reportType])

  const toggleSection = (section: string) => {
    setSections((current) => (current.includes(section) ? current.filter((item) => item !== section) : [...current, section]))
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
        <div>
          <h1 className="page-title" style={{ color: '#534AB7' }}>
            Report
          </h1>
          <p style={{ marginTop: 6, fontSize: 13, color: 'var(--ng-gray-400)' }}>PDF atleta, squadra, settimanale</p>
        </div>
        <button type="button" className="ng-btn" style={{ background: '#534AB7', borderColor: '#534AB7', color: '#EEEDFE' }}>
          + Nuovo Report
        </button>
      </header>

      {error ? (
        <div className="ng-card" style={{ marginBottom: 20, padding: 14, borderColor: '#F7C1C1', background: 'var(--ng-red-50)', color: 'var(--ng-red-800)' }}>
          {error}
        </div>
      ) : null}

      <section style={{ display: 'grid', gridTemplateColumns: 'repeat(3, minmax(0, 1fr))', gap: 12, marginBottom: 24 }}>
        {([
          ['athlete', <UserRound size={20} />],
          ['team', <Shield size={20} />],
          ['weekly', <FileBarChart2 size={20} />],
        ] as const).map(([type, icon]) => {
          const item = reportTypeConfig[type]
          const selected = reportType === type
          return (
            <button
              key={type}
              type="button"
              onClick={() => setReportType(type)}
              className="ng-report-type-card"
              style={{
                textAlign: 'left',
                background: selected ? `${item.accent}08` : '#fff',
                border: `${selected ? 2 : 1}px solid ${item.accent}`,
                borderRadius: 12,
                padding: 16,
                cursor: 'pointer',
              }}
            >
              <div
                style={{
                  width: 40,
                  height: 40,
                  borderRadius: 10,
                  display: 'inline-flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  background: `${item.accent}14`,
                  color: item.accent,
                }}
              >
                {icon}
              </div>
              <div style={{ marginTop: 12, fontSize: 14, fontWeight: 600, color: 'var(--ng-gray-900)' }}>{item.title}</div>
              <div style={{ marginTop: 6, fontSize: 12, color: 'var(--ng-gray-400)' }}>{item.description}</div>
            </button>
          )
        })}
      </section>

      <section className="ng-card" style={{ padding: 16, marginBottom: 24 }}>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: 12 }}>
          <select className="ng-select" value={selectedEntity} onChange={(event) => setSelectedEntity(event.target.value)}>
            <option value="">{reportType === 'team' ? 'Seleziona squadra' : 'Seleziona atleta'}</option>
            {entities.map((entity) => (
              <option key={entity.value} value={entity.value}>
                {entity.label}
              </option>
            ))}
          </select>
          <input className="ng-input" type="date" value={from} onChange={(event) => setFrom(event.target.value)} />
          <input className="ng-input" type="date" value={to} onChange={(event) => setTo(event.target.value)} />
        </div>
        <div style={{ marginTop: 16 }}>
          <div className="section-label" style={{ marginBottom: 10 }}>Sezioni da includere</div>
          <div style={{ display: 'grid', gap: 10 }}>
            {['Wellness', 'ML predictions', 'Sessioni', 'Infortuni', 'Video clips'].map((section) => (
              <label key={section} style={{ display: 'flex', alignItems: 'center', gap: 10, fontSize: 13, color: 'var(--ng-gray-600)' }}>
                <input type="checkbox" checked={sections.includes(section)} onChange={() => toggleSection(section)} />
                {section}
              </label>
            ))}
          </div>
        </div>
        <button type="button" className="ng-btn" style={{ width: '100%', justifyContent: 'center', marginTop: 18, background: '#534AB7', borderColor: '#534AB7', color: '#fff' }}>
          Genera PDF
        </button>
      </section>

      <section className="ng-card" style={{ overflow: 'hidden' }}>
        <table className="ng-table">
          <thead>
            <tr>
              {['Nome', 'Tipo', 'Periodo', 'Generato il', 'Azioni'].map((head) => (
                <th key={head}>{head}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {mockReports.map((report) => {
              const accent = report.type === 'athlete' ? '#534AB7' : report.type === 'team' ? '#3B6D11' : '#185FA5'
              return (
                <tr key={report.id}>
                  <td style={{ fontWeight: 600, color: 'var(--ng-gray-900)' }}>{report.name}</td>
                  <td>
                    <span style={{ borderRadius: 20, padding: '3px 8px', fontSize: 10, border: `0.5px solid ${accent}30`, color: accent, background: `${accent}10` }}>
                      {report.badge}
                    </span>
                  </td>
                  <td>{report.period}</td>
                  <td className="ng-mono">{report.createdAt}</td>
                  <td>
                    <div style={{ display: 'flex', gap: 8 }}>
                      <button type="button" className="ng-btn" style={{ height: 30, padding: '0 10px' }}>Download</button>
                      <button type="button" className="ng-btn" style={{ height: 30, padding: '0 10px' }}>Elimina</button>
                    </div>
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </section>
    </div>
  )
}
