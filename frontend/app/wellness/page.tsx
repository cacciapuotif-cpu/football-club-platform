'use client'

import Link from 'next/link'
import { useEffect, useMemo, useState } from 'react'
import { AlertTriangle, Grid2X2, LayoutList, Moon, Shield } from 'lucide-react'
import { API_URL } from '@/lib/api'

type PlayerRecord = {
  id: string
  first_name: string
  last_name: string
  role_primary?: string | null
}

type TeamRecord = {
  id: string
  name: string
  category?: string | null
}

type WellnessEntry = {
  id: string
  date: string
  player_id: string
  sleep_hours: number | null
  sleep_quality: number | null
  fatigue_rating: number | null
  stress_rating: number | null
  mood_rating: number | null
  hydration_rating: number | null
  training_load: number | null
}

type WellnessRow = {
  id: string
  athlete: string
  role: string
  date: string
  readiness: number
  wellness: number
  sleep: number
  load: number
  status: 'optimal' | 'caution' | 'danger'
}

const statusConfig = {
  optimal: { label: 'Ottimale', accent: '#3B6D11', border: '#C0DD97', bg: '#EAF3DE' },
  caution: { label: 'Attenzione', accent: '#854F0B', border: '#FAC775', bg: '#FAEEDA' },
  danger: { label: 'Rischio', accent: '#A32D2D', border: '#F7C1C1', bg: '#FCEBEB' },
} as const

const roleLabels: Record<string, string> = {
  GK: 'POR',
  DF: 'DIF',
  MF: 'CEN',
  FW: 'ATT',
}

function clamp(value: number, min: number, max: number) {
  return Math.min(max, Math.max(min, value))
}

function formatDate(value: string) {
  return new Intl.DateTimeFormat('it-IT', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
  }).format(new Date(value))
}

function toRow(entry: WellnessEntry, player?: PlayerRecord): WellnessRow {
  const sleepQuality = entry.sleep_quality ?? 3
  const fatigue = entry.fatigue_rating ?? 3
  const stress = entry.stress_rating ?? 3
  const mood = entry.mood_rating ?? 3
  const hydration = entry.hydration_rating ?? 3
  const sleepHours = entry.sleep_hours ?? 0
  const trainingLoad = entry.training_load ?? 0

  const readiness = clamp(
    Math.round(
      55 +
        sleepQuality * 8 +
        mood * 4 +
        hydration * 3 -
        fatigue * 7 -
        stress * 5 +
        Math.min(sleepHours, 8.5) * 2
    ),
    35,
    98
  )
  const wellness = clamp(
    Number((((sleepQuality + mood + hydration) / 3) * 2).toFixed(1)),
    1,
    10
  )
  const status: WellnessRow['status'] =
    readiness >= 80 ? 'optimal' : readiness >= 65 ? 'caution' : 'danger'

  return {
    id: entry.id,
    athlete: player ? `${player.first_name} ${player.last_name}` : 'Atleta',
    role: roleLabels[player?.role_primary || ''] || (player?.role_primary || '-'),
    date: entry.date,
    readiness,
    wellness,
    sleep: Number((sleepHours || 0).toFixed(1)),
    load: Math.round(trainingLoad),
    status,
  }
}

export default function WellnessPage() {
  const [rows, setRows] = useState<WellnessRow[]>([])
  const [players, setPlayers] = useState<Record<string, PlayerRecord>>({})
  const [teams, setTeams] = useState<TeamRecord[]>([])
  const [selectedTeam, setSelectedTeam] = useState('')
  const [view, setView] = useState<'grid' | 'table'>('grid')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    void loadReferenceData()
  }, [])

  useEffect(() => {
    if (Object.keys(players).length === 0) return
    void loadEntries(selectedTeam)
  }, [players, selectedTeam])

  async function loadReferenceData() {
    try {
      setLoading(true)
      setError(null)

      const [playersRes, teamsRes] = await Promise.all([
        fetch(`${API_URL}/players?limit=300`),
        fetch(`${API_URL}/teams?page=1&page_size=100`),
      ])

      const playersData = playersRes.ok ? await playersRes.json() : []
      const teamsData = teamsRes.ok ? await teamsRes.json() : { teams: [] }

      const playerMap = Object.fromEntries(
        (Array.isArray(playersData) ? playersData : []).map((player: PlayerRecord) => [player.id, player])
      )

      setPlayers(playerMap)
      setTeams(Array.isArray(teamsData?.teams) ? teamsData.teams : [])
    } catch (loadError) {
      setError(loadError instanceof Error ? loadError.message : 'Errore nel caricamento')
    } finally {
      setLoading(false)
    }
  }

  async function loadEntries(teamId: string) {
    try {
      setLoading(true)
      setError(null)

      const url = new URL(`${API_URL}/wellness`)
      url.searchParams.set('limit', '120')
      if (teamId) {
        url.searchParams.set('team_id', teamId)
      }

      const response = await fetch(url.toString())
      if (!response.ok) {
        throw new Error('Impossibile caricare le entry wellness')
      }

      const entries: WellnessEntry[] = await response.json()
      const nextRows = entries
        .map((entry) => toRow(entry, players[entry.player_id]))
        .sort((left, right) => {
          if (left.date === right.date) return left.athlete.localeCompare(right.athlete)
          return right.date.localeCompare(left.date)
        })

      setRows(nextRows)
    } catch (loadError) {
      setError(loadError instanceof Error ? loadError.message : 'Errore nel caricamento')
      setRows([])
    } finally {
      setLoading(false)
    }
  }

  const summary = useMemo(() => {
    return {
      optimal: rows.filter((row) => row.status === 'optimal').length,
      caution: rows.filter((row) => row.status === 'caution').length,
      danger: rows.filter((row) => row.status === 'danger').length,
    }
  }, [rows])

  return (
    <div className="ng-page">
      <header
        style={{
          display: 'flex',
          alignItems: 'flex-start',
          justifyContent: 'space-between',
          gap: 16,
          flexWrap: 'wrap',
          marginBottom: 24,
        }}
      >
        <div>
          <h1 className="page-title" style={{ color: 'var(--ng-red-600)' }}>
            Wellness Snapshot
          </h1>
          <p style={{ marginTop: 6, fontSize: 13, color: 'var(--ng-gray-400)' }}>
            Ultime entry reali di sonno, recupero e carico registrate nel sistema.
          </p>
        </div>
        <div style={{ display: 'flex', gap: 10, alignItems: 'center', flexWrap: 'wrap' }}>
          <select value={selectedTeam} onChange={(event) => setSelectedTeam(event.target.value)} className="ng-select" style={{ minWidth: 220 }}>
            <option value="">Tutte le squadre</option>
            {teams.map((team) => (
              <option key={team.id} value={team.id}>
                {[team.name, team.category].filter(Boolean).join(' • ')}
              </option>
            ))}
          </select>
          <Link href="/wellness/new" className="ng-btn ng-btn-primary" style={{ textDecoration: 'none' }}>
            Nuova Entry
          </Link>
          <div
            style={{
              background: '#fff',
              border: '0.5px solid var(--ng-gray-200)',
              borderRadius: 8,
              padding: 4,
              display: 'inline-flex',
              gap: 4,
            }}
          >
            <button
              type="button"
              onClick={() => setView('grid')}
              className="ng-btn"
              style={{
                height: 30,
                padding: '0 12px',
                background: view === 'grid' ? 'var(--ng-red-50)' : 'transparent',
                borderColor: view === 'grid' ? '#F7C1C1' : 'transparent',
                color: view === 'grid' ? 'var(--ng-red-800)' : 'var(--ng-gray-600)',
              }}
            >
              <Grid2X2 size={14} /> Grid
            </button>
            <button
              type="button"
              onClick={() => setView('table')}
              className="ng-btn"
              style={{
                height: 30,
                padding: '0 12px',
                background: view === 'table' ? 'var(--ng-red-50)' : 'transparent',
                borderColor: view === 'table' ? '#F7C1C1' : 'transparent',
                color: view === 'table' ? 'var(--ng-red-800)' : 'var(--ng-gray-600)',
              }}
            >
              <LayoutList size={14} /> Lista
            </button>
          </div>
        </div>
      </header>

      {error ? (
        <div className="ng-card" style={{ marginBottom: 16, padding: 14, borderColor: '#F7C1C1', background: '#FCEBEB', color: '#791F1F' }}>
          {error}
        </div>
      ) : null}

      <section className="ng-wellness-grid" style={{ marginBottom: 24 }}>
        {[
          { key: 'optimal', label: 'Ottimali', icon: <Shield size={18} />, value: summary.optimal },
          { key: 'caution', label: 'Attenzione', icon: <Moon size={18} />, value: summary.caution },
          { key: 'danger', label: 'Rischio', icon: <AlertTriangle size={18} />, value: summary.danger },
        ].map((item) => {
          const conf = statusConfig[item.key as keyof typeof statusConfig]
          return (
            <article
              key={item.key}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: 14,
                background: '#fff',
                border: `0.5px solid ${conf.border}`,
                borderRadius: 10,
                padding: '14px 16px',
              }}
            >
              <div
                style={{
                  width: 38,
                  height: 38,
                  borderRadius: 10,
                  background: conf.bg,
                  color: conf.accent,
                  display: 'inline-flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                }}
              >
                {item.icon}
              </div>
              <div>
                <div className="ng-mono" style={{ fontSize: 28, fontWeight: 600, color: conf.accent }}>
                  {item.value}
                </div>
                <div style={{ fontSize: 12, color: 'var(--ng-gray-400)' }}>{item.label}</div>
              </div>
            </article>
          )
        })}
      </section>

      {loading ? (
        <div className="ng-card" style={{ padding: 24, textAlign: 'center', color: 'var(--ng-gray-400)' }}>
          Caricamento entry wellness...
        </div>
      ) : null}

      {!loading && rows.length === 0 ? (
        <div className="ng-card" style={{ padding: 24, textAlign: 'center', color: 'var(--ng-gray-400)' }}>
          Nessuna entry wellness disponibile per i filtri attuali.
        </div>
      ) : null}

      {!loading && rows.length > 0 && view === 'grid' ? (
        <section className="ng-wellness-grid">
          {rows.map((row) => {
            const conf = statusConfig[row.status]
            return (
              <article
                key={row.id}
                style={{
                  background: '#fff',
                  border: '0.5px solid var(--ng-gray-200)',
                  borderLeft: `3px solid ${conf.accent}`,
                  borderRadius: 12,
                  borderTopLeftRadius: 0,
                  borderBottomLeftRadius: 0,
                  padding: 16,
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', gap: 12, alignItems: 'flex-start' }}>
                  <div>
                    <div style={{ fontSize: 14, fontWeight: 600, color: conf.accent }}>{row.athlete}</div>
                    <div style={{ fontSize: 11, color: 'var(--ng-gray-400)', marginTop: 2 }}>
                      {row.role} · {formatDate(row.date)}
                    </div>
                  </div>
                  <div className="ng-mono" style={{ fontSize: 22, fontWeight: 600, color: conf.accent }}>
                    {row.readiness}
                  </div>
                </div>
                <div
                  style={{
                    height: 4,
                    background: 'var(--ng-gray-100)',
                    borderRadius: 99,
                    marginTop: 16,
                    overflow: 'hidden',
                  }}
                >
                  <div
                    style={{
                      width: `${row.readiness}%`,
                      height: '100%',
                      background: conf.accent,
                      transition: 'width 0.5s ease',
                    }}
                  />
                </div>
                <div
                  className="ng-player-metrics-row"
                  style={{
                    marginTop: 16,
                    display: 'grid',
                    gridTemplateColumns: 'repeat(3, minmax(0, 1fr))',
                    gap: 10,
                    textAlign: 'center',
                  }}
                >
                  {[
                    ['Wellness', `${row.wellness.toFixed(1)}/10`],
                    ['Sonno', `${row.sleep.toFixed(1)}h`],
                    ['Load', row.load > 0 ? row.load.toString() : '-'],
                  ].map(([label, value]) => (
                    <div key={label}>
                      <div style={{ fontSize: 10, color: 'var(--ng-gray-400)', textTransform: 'uppercase', letterSpacing: '0.07em' }}>{label}</div>
                      <div className="ng-mono" style={{ marginTop: 6, fontSize: 15, fontWeight: 500 }}>{value}</div>
                    </div>
                  ))}
                </div>
                <Link
                  href={`/wellness/${row.id}`}
                  style={{
                    marginTop: 16,
                    width: '100%',
                    display: 'inline-flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    textDecoration: 'none',
                    background: `${conf.accent}12`,
                    border: `0.5px solid ${conf.accent}30`,
                    color: conf.accent,
                    borderRadius: 8,
                    height: 36,
                    fontSize: 13,
                    fontWeight: 500,
                  }}
                >
                  Apri Entry →
                </Link>
              </article>
            )
          })}
        </section>
      ) : null}

      {!loading && rows.length > 0 && view === 'table' ? (
        <section
          style={{
            background: '#fff',
            border: '0.5px solid var(--ng-gray-200)',
            borderRadius: 12,
            overflow: 'hidden',
          }}
        >
          <table style={{ width: '100%', borderCollapse: 'collapse' }}>
            <thead>
              <tr style={{ background: '#F8F7F4', textAlign: 'left' }}>
                {['Data', 'Atleta', 'Readiness', 'Wellness', 'Sonno', 'Load', ''].map((label) => (
                  <th key={label} style={{ padding: '14px 16px', fontSize: 11, color: 'var(--ng-gray-400)', textTransform: 'uppercase', letterSpacing: '0.08em' }}>
                    {label}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.id} style={{ borderTop: '0.5px solid var(--ng-gray-200)' }}>
                  <td style={{ padding: '16px' }}>{formatDate(row.date)}</td>
                  <td style={{ padding: '16px' }}>
                    <div style={{ fontWeight: 600, color: 'var(--ng-gray-900)' }}>{row.athlete}</div>
                    <div style={{ fontSize: 11, color: 'var(--ng-gray-400)' }}>{row.role}</div>
                  </td>
                  <td style={{ padding: '16px' }} className="ng-mono">
                    {row.readiness}
                  </td>
                  <td style={{ padding: '16px' }} className="ng-mono">
                    {row.wellness.toFixed(1)}
                  </td>
                  <td style={{ padding: '16px' }} className="ng-mono">
                    {row.sleep.toFixed(1)}h
                  </td>
                  <td style={{ padding: '16px' }} className="ng-mono">
                    {row.load > 0 ? row.load : '-'}
                  </td>
                  <td style={{ padding: '16px' }}>
                    <Link href={`/wellness/${row.id}`} className="ng-table-action" style={{ textDecoration: 'none' }}>
                      Dettagli →
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      ) : null}
    </div>
  )
}
