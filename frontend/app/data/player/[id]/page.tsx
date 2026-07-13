'use client'

import { useEffect, useMemo, useState } from 'react'
import { useParams } from 'next/navigation'
import Link from 'next/link'
import { API_URL } from '@/lib/api'

import { getAccessToken } from '@/lib/auth/session'
interface MetricsRow {
  date: string
  sleep_hours?: number | null
  sleep_quality?: number | null
  fatigue?: number | null
  stress?: number | null
  mood?: number | null
  doms?: number | null
  resting_hr_bpm?: number | null
  hrv_ms?: number | null
  rpe_post?: number | null
  total_distance?: number | null
  hsr?: number | null
  sprint_count?: number | null
  body_weight_kg?: number | null
  [key: string]: string | number | null | undefined
}

interface MetricsResponse {
  player_id: string
  date_from: string
  date_to: string
  rows: MetricsRow[]
}

const availableMetrics = [
  { key: 'sleep_hours', label: 'Ore Sonno' },
  { key: 'sleep_quality', label: 'Qualità Sonno' },
  { key: 'fatigue', label: 'Fatica' },
  { key: 'stress', label: 'Stress' },
  { key: 'mood', label: 'Umore' },
  { key: 'doms', label: 'DOMS' },
  { key: 'resting_hr_bpm', label: 'FC Riposo' },
  { key: 'hrv_ms', label: 'HRV' },
  { key: 'rpe_post', label: 'RPE' },
  { key: 'total_distance', label: 'Distanza' },
  { key: 'hsr', label: 'HSR' },
  { key: 'sprint_count', label: 'Sprint' },
  { key: 'body_weight_kg', label: 'Peso' },
]

export default function PlayerDataPage() {
  const params = useParams()
  const playerId = params.id as string

  const [data, setData] = useState<MetricsResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [dateFrom, setDateFrom] = useState(() => {
    const d = new Date()
    d.setDate(d.getDate() - 90)
    return d.toISOString().split('T')[0]
  })
  const [dateTo, setDateTo] = useState(() => new Date().toISOString().split('T')[0])
  const [selectedMetrics, setSelectedMetrics] = useState<string[]>([])

  useEffect(() => {
    void fetchData()
  }, [playerId, dateFrom, dateTo])

  const fetchData = async () => {
    try {
      setLoading(true)
      const token = getAccessToken()
      const headers: HeadersInit = { 'Content-Type': 'application/json' }
      if (token) {
        headers['Authorization'] = `Bearer ${token}`
      }

      const metricsParam = selectedMetrics.length > 0 ? selectedMetrics.join(',') : undefined
      const url = new URL(`${API_URL}/players/${playerId}/metrics`)
      url.searchParams.set('date_from', dateFrom)
      url.searchParams.set('date_to', dateTo)
      url.searchParams.set('grouping', 'day')
      if (metricsParam) url.searchParams.set('metrics', metricsParam)

      const response = await fetch(url.toString(), { headers })
      if (!response.ok) throw new Error('Errore nel caricamento dei dati')
      const result = await response.json()
      setData(result)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Errore sconosciuto')
    } finally {
      setLoading(false)
    }
  }

  const allColumns = useMemo(() => {
    if (data && data.rows.length > 0) {
      return Object.keys(data.rows[0]).filter((key) => key !== 'date')
    }
    return availableMetrics.map((metric) => metric.key)
  }, [data])

  const handleExportCSV = () => {
    if (!data || data.rows.length === 0) return

    const headers = ['Data', ...Object.keys(data.rows[0]).filter((k) => k !== 'date')]
    const csvContent = [
      headers.join(','),
      ...data.rows.map((row) => {
        const values = [row.date, ...headers.slice(1).map((h) => row[h] ?? '')]
        return values.map((v) => JSON.stringify(v)).join(',')
      }),
    ].join('\n')

    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' })
    const link = document.createElement('a')
    link.href = URL.createObjectURL(blob)
    link.download = `dati_${playerId}_${dateFrom}_${dateTo}.csv`
    link.click()
  }

  if (loading) {
    return (
      <div className="ng-page" style={{ maxWidth: 1200, padding: '28px 32px' }}>
        <div className="ng-card" style={{ padding: 24, textAlign: 'center', color: 'var(--ng-gray-400)' }}>
          Caricamento dataset atleta...
        </div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="ng-page" style={{ maxWidth: 1200, padding: '28px 32px' }}>
        <div className="ng-card" style={{ padding: 14, borderColor: '#F7C1C1', background: '#FCEBEB', color: '#791F1F' }}>
          {error}
        </div>
      </div>
    )
  }

  return (
    <div className="ng-page" style={{ maxWidth: 1200, padding: '28px 32px' }}>
      <header style={{ marginBottom: 20 }}>
        <Link href="/data" style={{ color: '#185FA5', textDecoration: 'none', fontSize: 12 }}>
          ← Torna alle data views
        </Link>
        <h1 className="page-title" style={{ marginTop: 10 }}>
          Dati Wellness/Performance
        </h1>
      </header>

      <section className="ng-card" style={{ padding: 16, marginBottom: 18 }}>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, minmax(0, 1fr))', gap: 12, marginBottom: 14 }}>
          <div>
            <label className="section-label" style={{ display: 'block', marginBottom: 6 }}>
              Da
            </label>
            <input type="date" value={dateFrom} onChange={(e) => setDateFrom(e.target.value)} className="ng-input" />
          </div>
          <div>
            <label className="section-label" style={{ display: 'block', marginBottom: 6 }}>
              A
            </label>
            <input type="date" value={dateTo} onChange={(e) => setDateTo(e.target.value)} className="ng-input" />
          </div>
          <div style={{ display: 'flex', alignItems: 'flex-end' }}>
            <button type="button" onClick={fetchData} className="ng-btn ng-btn-primary" style={{ width: '100%', justifyContent: 'center' }}>
              Aggiorna
            </button>
          </div>
          <div style={{ display: 'flex', alignItems: 'flex-end' }}>
            <button type="button" onClick={handleExportCSV} className="ng-btn" style={{ width: '100%', justifyContent: 'center' }}>
              Export CSV
            </button>
          </div>
        </div>

        <div>
          <label className="section-label" style={{ display: 'block', marginBottom: 8 }}>
            Metriche da visualizzare
          </label>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 10 }}>
            {availableMetrics.map((metric) => (
              <label key={metric.key} style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 12, color: '#5F5E5A', cursor: 'pointer' }}>
                <input
                  type="checkbox"
                  checked={selectedMetrics.includes(metric.key)}
                  onChange={(e) => {
                    if (e.target.checked) {
                      setSelectedMetrics([...selectedMetrics, metric.key])
                    } else {
                      setSelectedMetrics(selectedMetrics.filter((m) => m !== metric.key))
                    }
                  }}
                />
                {metric.label}
              </label>
            ))}
          </div>
        </div>
      </section>

      {data && data.rows.length > 0 ? (
        <section className="ng-card" style={{ overflowX: 'auto' }}>
          <table className="ng-table">
            <thead>
              <tr>
                <th>Data</th>
                {allColumns.map((col) => {
                  const metric = availableMetrics.find((m) => m.key === col)
                  return <th key={col}>{metric?.label || col}</th>
                })}
              </tr>
            </thead>
            <tbody>
              {data.rows.map((row) => (
                <tr key={row.date}>
                  <td>{new Date(row.date).toLocaleDateString('it-IT')}</td>
                  {allColumns.map((col) => (
                    <td key={col} className="ng-mono">
                      {row[col] !== null && row[col] !== undefined ? String(row[col]) : '-'}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      ) : (
        <div className="ng-card" style={{ padding: 28, textAlign: 'center', color: '#888780' }}>
          Nessun dato disponibile per il periodo selezionato
        </div>
      )}
    </div>
  )
}
