'use client'

import { useEffect, useMemo, useState } from 'react'
import { useRouter } from 'next/navigation'
import { API_URL } from '@/lib/api'

import { getAccessToken } from '@/lib/auth/session'
interface SyncMetrics {
  success_rate: number
  failure_rate: number
  total_operations: number
  daily_stats: DailyStat[]
  operation_counts: Record<string, number>
  avg_durations_ms: Record<string, number>
  recent_operations: RecentOperation[]
  timestamp: string
}

interface DailyStat {
  date: string
  operation_type: string
  status: string
  count: number
  avg_duration_ms: number | null
}

interface RecentOperation {
  id: string
  tenant_id: string | null
  operation_type: string
  status: string
  source_id: string | null
  target_id: string | null
  duration_ms: number | null
  error_message: string | null
  created_at: string
}

function formatPercentage(value: number) {
  return `${(value * 100).toFixed(1)}%`
}

function formatDateTime(dateStr: string) {
  return new Date(dateStr).toLocaleString('it-IT')
}

function getStatusToken(status: string) {
  if (status === 'success') return { label: 'Attivo', color: '#3B6D11', bg: '#EAF3DE' }
  if (status === 'failure') return { label: 'Offline', color: '#E24B4A', bg: '#FCEBEB' }
  return { label: 'Degradato', color: '#EF9F27', bg: '#FAEEDA' }
}

function getOperationTypeLabel(type: string) {
  const labels: Record<string, string> = {
    player_to_athlete: 'Player → Athlete',
    wellness_to_readings: 'Wellness → Readings',
    session_to_session: 'Session → Session',
    bulk_migration: 'Bulk Migration',
  }
  return labels[type] || type
}

export default function SyncMonitoringPage() {
  const router = useRouter()
  const [metrics, setMetrics] = useState<SyncMetrics | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [autoRefresh, setAutoRefresh] = useState(true)

  const fetchMetrics = async () => {
    try {
      const token = getAccessToken()
      const headers: HeadersInit = { 'Content-Type': 'application/json' }

      if (process.env.NEXT_PUBLIC_SKIP_AUTH !== 'true' && token) {
        headers['Authorization'] = `Bearer ${token}`
      }

      const response = await fetch(`${API_URL}/sync/metrics`, { headers })
      if (!response.ok) {
        throw new Error('Failed to fetch sync metrics')
      }

      const data = await response.json()
      setMetrics(data)
      setError(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unknown error')
      console.error('Error fetching sync metrics:', err)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (process.env.NEXT_PUBLIC_SKIP_AUTH !== 'true') {
      const token = getAccessToken()
      if (!token) {
        router.push('/login')
        return
      }
    }

    void fetchMetrics()

    let interval: NodeJS.Timeout | null = null
    if (autoRefresh) {
      interval = setInterval(fetchMetrics, 5000)
    }
    return () => {
      if (interval) clearInterval(interval)
    }
  }, [router, autoRefresh])

  const serviceCards = useMemo(() => {
    if (!metrics) return []
    const recent = metrics.recent_operations.slice(0, 12)
    return Object.entries(metrics.operation_counts).map(([key, count]) => {
      const token = key.endsWith('success')
        ? getStatusToken('success')
        : key.endsWith('failure')
          ? getStatusToken('failure')
          : getStatusToken('running')
      return {
        key,
        label: getOperationTypeLabel(key.replace(/_(success|failure)$/, '')),
        count,
        status: token,
        lastSync: recent.find((item) => item.operation_type === key.replace(/_(success|failure)$/, ''))?.created_at || metrics.timestamp,
      }
    })
  }, [metrics])

  if (loading && !metrics) {
    return (
      <div className="ng-page" style={{ maxWidth: 1200, padding: '28px 32px' }}>
        <div className="ng-card" style={{ padding: 24, textAlign: 'center', color: 'var(--ng-gray-400)' }}>
          Loading sync monitoring data...
        </div>
      </div>
    )
  }

  if (error && !metrics) {
    return (
      <div className="ng-page" style={{ maxWidth: 1200, padding: '28px 32px' }}>
        <div className="ng-card" style={{ padding: 16, borderColor: '#F7C1C1', background: '#FCEBEB', color: '#791F1F' }}>
          <div style={{ fontWeight: 600, marginBottom: 6 }}>Errore</div>
          <div>{error}</div>
          <button type="button" onClick={fetchMetrics} className="ng-btn" style={{ marginTop: 12 }}>
            Retry
          </button>
        </div>
      </div>
    )
  }

  if (!metrics) return null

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
          <h1 className="page-title">Sync Monitoring</h1>
          <p style={{ marginTop: 6, fontSize: 13, color: 'var(--ng-gray-400)' }}>
            Stato dei servizi di sincronizzazione e ultime operazioni eseguite.
          </p>
        </div>
        <div style={{ display: 'flex', gap: 10, alignItems: 'center', flexWrap: 'wrap' }}>
          <label style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 12, color: 'var(--ng-gray-600)' }}>
            <input type="checkbox" checked={autoRefresh} onChange={(e) => setAutoRefresh(e.target.checked)} />
            Auto-refresh 5s
          </label>
          <button type="button" onClick={fetchMetrics} className="ng-btn">
            Refresh now
          </button>
        </div>
      </header>

      <section style={{ display: 'grid', gridTemplateColumns: 'repeat(3, minmax(0, 1fr))', gap: 12, marginBottom: 20 }}>
        <div className="ng-card" style={{ padding: 16 }}>
          <div className="section-label" style={{ marginBottom: 4 }}>Success rate</div>
          <div className="ng-mono" style={{ fontSize: 26, fontWeight: 700, color: '#3B6D11' }}>{formatPercentage(metrics.success_rate)}</div>
          <div style={{ marginTop: 6, fontSize: 12, color: '#888780' }}>{metrics.total_operations} operazioni totali</div>
        </div>
        <div className="ng-card" style={{ padding: 16 }}>
          <div className="section-label" style={{ marginBottom: 4 }}>Failure rate</div>
          <div className="ng-mono" style={{ fontSize: 26, fontWeight: 700, color: '#E24B4A' }}>{formatPercentage(metrics.failure_rate)}</div>
          <div style={{ marginTop: 6, fontSize: 12, color: '#888780' }}>Monitorare anomalie e retry</div>
        </div>
        <div className="ng-card" style={{ padding: 16 }}>
          <div className="section-label" style={{ marginBottom: 4 }}>Ultima sync</div>
          <div className="ng-mono" style={{ fontSize: 18, fontWeight: 700, color: '#1A1917' }}>{formatDateTime(metrics.timestamp)}</div>
          <div style={{ marginTop: 6, fontSize: 12, color: '#888780' }}>Timestamp di raccolta metriche</div>
        </div>
      </section>

      <section style={{ display: 'grid', gridTemplateColumns: 'repeat(3, minmax(0, 1fr))', gap: 12, marginBottom: 20 }}>
        {serviceCards.map((service) => (
          <article key={service.key} className="ng-card" style={{ padding: 16 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 12 }}>
              <div style={{ fontSize: 13, fontWeight: 600, color: '#1A1917' }}>{service.label}</div>
              <span
                style={{
                  background: service.status.bg,
                  color: service.status.color,
                  borderRadius: 20,
                  padding: '3px 8px',
                  fontSize: 10,
                  fontWeight: 600,
                }}
              >
                {service.status.label}
              </span>
            </div>
            <div className="ng-mono" style={{ marginTop: 12, fontSize: 24, fontWeight: 700, color: '#1A1917' }}>
              {service.count}
            </div>
            <div style={{ marginTop: 6, fontSize: 11, color: '#888780' }}>Ultima sync</div>
            <div className="ng-mono" style={{ marginTop: 3, fontSize: 11, color: '#5F5E5A' }}>
              {formatDateTime(service.lastSync)}
            </div>
          </article>
        ))}
      </section>

      <section className="ng-card" style={{ overflow: 'hidden' }}>
        <div style={{ padding: 16, borderBottom: '0.5px solid #D3D1C7', fontSize: 13, fontWeight: 600, color: '#1A1917' }}>
          Recent operations
        </div>
        <table className="ng-table">
          <thead>
            <tr>
              {['Time', 'Operation', 'Status', 'Duration', 'Error'].map((head) => (
                <th key={head}>{head}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {metrics.recent_operations.slice(0, 50).map((op) => {
              const token = getStatusToken(op.status)
              return (
                <tr key={op.id}>
                  <td className="ng-mono">{formatDateTime(op.created_at)}</td>
                  <td>{getOperationTypeLabel(op.operation_type)}</td>
                  <td>
                    <span
                      style={{
                        background: token.bg,
                        color: token.color,
                        borderRadius: 20,
                        padding: '3px 8px',
                        fontSize: 10,
                        fontWeight: 600,
                      }}
                    >
                      {token.label}
                    </span>
                  </td>
                  <td className="ng-mono">{op.duration_ms ? `${op.duration_ms.toFixed(2)}ms` : '-'}</td>
                  <td style={{ color: op.error_message ? '#A32D2D' : '#888780' }}>{op.error_message || '-'}</td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </section>
    </div>
  )
}
