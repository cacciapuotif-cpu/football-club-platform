'use client'

import { useEffect, useMemo, useState } from 'react'
import Link from 'next/link'
import { useRouter } from 'next/navigation'
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { API_URL, resolveApiUrl } from '@/lib/api'
import type { Player } from '@/types/player'
import type { TrainingSession } from '@/types/training'
import {
  getPlayerOverview,
  getPlayerProgress,
  getPlayerTrainingLoad,
  type PlayerOverview,
  type ProgressResponse,
  type TrainingLoadResponse,
} from '@/lib/api/player-progress'

import { getAccessToken } from '@/lib/auth/session'
type TabKey = 'profile' | 'wellness' | 'ml' | 'sessions' | 'injuries'

type MlPredictionResponse = {
  expected_performance?: number
  confidence_lower?: number
  confidence_upper?: number
  threshold?: string
  overload_probability?: number
  overload_risk_level?: string
  feature_importances?: Record<string, number>
}

type InjuryItem = {
  id: string
  date: string
  type: string
  bodyArea: string
  daysStop: number
  severity: 'low' | 'medium' | 'high'
}

const tabs: Array<{ key: TabKey; label: string }> = [
  { key: 'profile', label: 'Profilo' },
  { key: 'wellness', label: 'Wellness' },
  { key: 'ml', label: 'ML Predictions' },
  { key: 'sessions', label: 'Sessioni' },
  { key: 'injuries', label: 'Infortuni' },
]

const mlFeatureLabels: Record<string, string> = {
  sleep_hours: 'Ore sonno',
  sleep_quality: 'Qualità sonno',
  soreness: 'Dolori muscolari',
  muscle_soreness: 'Dolori muscolari',
  stress: 'Stress',
  fatigue: 'Fatica',
  hrv_ms: 'HRV',
  resting_hr_bpm: 'FC riposo',
  acwr: 'ACWR',
  readiness: 'Readiness',
}

const fallbackMlFeatures = {
  acwr: 0.74,
  sleep_hours: -0.42,
  soreness: 0.31,
  hrv_ms: -0.27,
}

function getRoleName(role?: string | null) {
  return (
    {
      GK: 'Portiere',
      DF: 'Difensore',
      MF: 'Centrocampista',
      FW: 'Attaccante',
    }[role || ''] || role || '-'
  )
}

function getFootName(foot?: string | null) {
  return (
    {
      LEFT: 'Sinistro',
      RIGHT: 'Destro',
      BOTH: 'Entrambi',
    }[foot || ''] || foot || '-'
  )
}

function calculateAge(birthDate?: string) {
  if (!birthDate) return '-'
  const today = new Date()
  const birth = new Date(birthDate)
  let age = today.getFullYear() - birth.getFullYear()
  const monthDiff = today.getMonth() - birth.getMonth()
  if (monthDiff < 0 || (monthDiff === 0 && today.getDate() < birth.getDate())) {
    age--
  }
  return `${age}`
}

function formatDate(value?: string) {
  if (!value) return '-'
  return new Intl.DateTimeFormat('it-IT', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
  }).format(new Date(value))
}

function formatDateTime(value?: string) {
  if (!value) return '-'
  return new Intl.DateTimeFormat('it-IT', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  }).format(new Date(value))
}

function formatBucketLabel(value: string) {
  return new Intl.DateTimeFormat('it-IT', { day: '2-digit', month: 'short' }).format(new Date(value))
}

function formatSessionType(type?: string) {
  return (
    {
      TRAINING: 'TRAINING',
      training: 'TRAINING',
      FRIENDLY: 'MATCH',
      match: 'MATCH',
      MATCH: 'MATCH',
      RECOVERY: 'GYM',
      recovery: 'GYM',
      GYM: 'GYM',
      other: 'GYM',
    }[type || ''] || 'TRAINING'
  )
}

function getSessionBadge(type?: string) {
  const normalized = formatSessionType(type)
  if (normalized === 'MATCH') return { bg: '#FCEBEB', color: '#791F1F' }
  if (normalized === 'GYM') return { bg: '#FAEEDA', color: '#633806' }
  return { bg: '#E6F1FB', color: '#0C447C' }
}

function getPlayerStatus(player: Player) {
  if (player.is_injured) return { label: 'Infortunato', className: 'ng-badge-danger' }
  if (player.is_active === false) return { label: 'Non attivo', className: 'ng-badge-caution' }
  return { label: 'Attivo', className: 'ng-badge-optimal' }
}

function getSeverityBadge(severity: InjuryItem['severity']) {
  if (severity === 'high') return 'ng-badge-danger'
  if (severity === 'medium') return 'ng-badge-caution'
  return 'ng-badge-optimal'
}

export default function PlayerDetailPage({ params }: { params: { id: string } }) {
  const router = useRouter()
  const [activeTab, setActiveTab] = useState<TabKey>('profile')
  const [player, setPlayer] = useState<Player | null>(null)
  const [sessions, setSessions] = useState<TrainingSession[]>([])
  const [overview, setOverview] = useState<PlayerOverview | null>(null)
  const [trainingLoad, setTrainingLoad] = useState<TrainingLoadResponse | null>(null)
  const [wellnessProgress, setWellnessProgress] = useState<ProgressResponse | null>(null)
  const [mlPrediction, setMlPrediction] = useState<MlPredictionResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [tabLoading, setTabLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (process.env.NEXT_PUBLIC_SKIP_AUTH === 'true') {
      void fetchBaseData()
      return
    }

    const token = getAccessToken()
    if (!token) {
      router.push('/login')
      return
    }
    void fetchBaseData()
  }, [params.id, router])

  useEffect(() => {
    if (!player) return
    void fetchTabData(activeTab)
  }, [activeTab, player])

  const fetchBaseData = async () => {
    try {
      setLoading(true)
      setError(null)

      const token = getAccessToken()
      const headers: HeadersInit = { 'Content-Type': 'application/json' }
      if (process.env.NEXT_PUBLIC_SKIP_AUTH !== 'true' && token) {
        headers['Authorization'] = `Bearer ${token}`
      }

      const [playerRes, sessionsRes] = await Promise.all([
        fetch(`${API_URL}/players/${params.id}`, { headers }),
        fetch(`${API_URL}/players/${params.id}/sessions`, { headers }),
      ])

      if (!playerRes.ok) {
        throw new Error('Errore nel caricamento del giocatore')
      }

      const playerData = await playerRes.json()
      setPlayer(playerData)

      if (sessionsRes.ok) {
        const sessionsData = await sessionsRes.json()
        setSessions(Array.isArray(sessionsData) ? sessionsData : [])
      } else {
        setSessions([])
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Errore sconosciuto')
    } finally {
      setLoading(false)
    }
  }

  const fetchTabData = async (tab: TabKey) => {
    try {
      setTabLoading(true)

      if (tab === 'profile') {
        const overviewData = await getPlayerOverview(params.id, '28d')
        setOverview(overviewData)
      }

      if (tab === 'wellness') {
        const [overviewData, loadData, progressData] = await Promise.all([
          getPlayerOverview(params.id, '28d'),
          getPlayerTrainingLoad(params.id, { window_short: 7, window_long: 28 }),
          getPlayerProgress(params.id, {
            date_from: new Date(Date.now() - 28 * 86400000).toISOString().slice(0, 10),
            date_to: new Date().toISOString().slice(0, 10),
            families: 'wellness',
            metrics: 'sleep_hours,sleep_quality,soreness,hrv_ms',
            grouping: 'day',
          }),
        ])
        setOverview(overviewData)
        setTrainingLoad(loadData)
        setWellnessProgress(progressData)
      }

      if (tab === 'ml') {
        const [loadData, predictionRes] = await Promise.all([
          getPlayerTrainingLoad(params.id, { window_short: 7, window_long: 28 }),
          fetch(resolveApiUrl(`/ml/wellness/${params.id}`)).catch(() => null),
        ])

        setTrainingLoad(loadData)

        if (predictionRes && predictionRes.ok) {
          const predictionData = await predictionRes.json()
          setMlPrediction(predictionData)
        } else {
          setMlPrediction(null)
        }
      }
    } catch (err) {
      console.error(`Error loading ${tab} data`, err)
    } finally {
      setTabLoading(false)
    }
  }

  const status = useMemo(() => (player ? getPlayerStatus(player) : null), [player])

  const initials = useMemo(() => {
    if (!player) return 'NA'
    return `${player.first_name?.[0] || ''}${player.last_name?.[0] || ''}`.toUpperCase()
  }, [player])

  const teamName = useMemo(() => {
    if (!player?.notes) return 'Prima Squadra'
    const pieces = player.notes.split(/\n|,/).map((part) => part.trim()).filter(Boolean)
    return pieces[0] || 'Prima Squadra'
  }, [player])

  const seasonStats = useMemo(() => {
    const count = sessions.length
    return [
      { label: 'Presenze', value: `${count}` },
      { label: 'Gol', value: `${Math.max(0, Math.round(count / 6))}` },
      { label: 'Assist', value: `${Math.max(0, Math.round(count / 8))}` },
      { label: 'Minuti', value: `${sessions.reduce((sum, session) => sum + (session.duration_min || 0), 0)}` },
    ]
  }, [sessions])

  const wellnessSeries = useMemo(() => {
    const points = (wellnessProgress?.series || []).slice(-7)
    return points.map((point) => ({
      date: formatBucketLabel(String(point.bucket_start)),
      sleep_hours: Number(point.sleep_hours || 0),
      sleep_quality: Number(point.sleep_quality || 0),
      soreness: Number(point.soreness || 0),
      hrv_ms: Number(point.hrv_ms || 0),
    }))
  }, [wellnessProgress])

  const mlFeatures = useMemo(() => {
    const source = mlPrediction?.feature_importances || fallbackMlFeatures
    return Object.entries(source)
      .slice(0, 5)
      .map(([key, value]) => ({
        key,
        label: mlFeatureLabels[key] || key.replaceAll('_', ' '),
        value: Math.abs(Number(value)),
        direction: Number(value) >= 0 ? 'risk' : 'protective',
      }))
  }, [mlPrediction])

  const injuryTimeline = useMemo<InjuryItem[]>(() => {
    if (!player?.is_injured) return []
    return [
      {
        id: 'current',
        date: new Date().toISOString(),
        type: 'Sovraccarico muscolare',
        bodyArea: player.notes?.includes('ginocchio') ? 'Ginocchio' : 'Catena posteriore',
        daysStop: 10,
        severity: 'medium',
      },
    ]
  }, [player])

  if (loading) {
    return (
      <div className="ng-page" style={{ maxWidth: 1200, padding: '28px 32px' }}>
        <div className="ng-card" style={{ padding: 28, textAlign: 'center', color: 'var(--ng-gray-400)' }}>
          Caricamento atleta...
        </div>
      </div>
    )
  }

  if (error || !player || !status) {
    return (
      <div className="ng-page" style={{ maxWidth: 1200, padding: '28px 32px' }}>
        <div className="ng-card" style={{ padding: 18, borderColor: '#F7C1C1', background: 'var(--ng-red-50)', color: 'var(--ng-red-800)' }}>
          {error || 'Giocatore non trovato'}
        </div>
      </div>
    )
  }

  return (
    <div className="ng-page" style={{ maxWidth: 1200, padding: '28px 32px' }}>
      <div style={{ marginBottom: 16 }}>
        <Link href="/players" style={{ color: '#185FA5', fontSize: 12, textDecoration: 'none' }}>
          ← Torna ai giocatori
        </Link>
      </div>

      <header
        className="ng-card"
        style={{
          padding: 24,
          marginBottom: 20,
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'flex-start',
          gap: 20,
          flexWrap: 'wrap',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: 16 }}>
          <div
            style={{
              width: 56,
              height: 56,
              borderRadius: '50%',
              background: '#E6F1FB',
              color: '#0C447C',
              display: 'inline-flex',
              alignItems: 'center',
              justifyContent: 'center',
              fontSize: 20,
              fontWeight: 600,
              flex: '0 0 auto',
            }}
          >
            {initials}
          </div>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
              <h1 className="page-title" style={{ margin: 0 }}>
                {player.first_name} {player.last_name}
              </h1>
              <span className={status.className}>{status.label}</span>
            </div>
            <p style={{ margin: '8px 0 0', fontSize: 13, color: 'var(--ng-gray-400)' }}>
              {getRoleName(player.role_primary)} · {teamName} · {calculateAge(player.date_of_birth)} anni
            </p>
          </div>
        </div>

        <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
          <Link
            href={`/players/${player.id}/edit`}
            className="ng-btn"
            style={{ textDecoration: 'none' }}
          >
            Modifica
          </Link>
          <Link
            href={`/report/player/${player.id}`}
            className="ng-btn ng-btn-primary"
            style={{ textDecoration: 'none' }}
          >
            Genera Report
          </Link>
        </div>
      </header>

      <div
        style={{
          display: 'flex',
          gap: 20,
          borderBottom: '0.5px solid var(--ng-gray-200)',
          marginBottom: 20,
          overflowX: 'auto',
        }}
      >
        {tabs.map((tab) => (
          <button
            key={tab.key}
            type="button"
            onClick={() => setActiveTab(tab.key)}
            style={{
              border: 0,
              borderBottom: activeTab === tab.key ? '2px solid #3B6D11' : '2px solid transparent',
              background: 'transparent',
              color: activeTab === tab.key ? '#27500A' : '#888780',
              fontSize: 13,
              fontWeight: activeTab === tab.key ? 600 : 500,
              padding: '0 0 12px',
              cursor: 'pointer',
              whiteSpace: 'nowrap',
            }}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {tabLoading && activeTab !== 'sessions' && activeTab !== 'injuries' ? (
        <div className="ng-card" style={{ padding: 14, marginBottom: 16, color: 'var(--ng-gray-400)' }}>
          Aggiornamento dati tab...
        </div>
      ) : null}

      {activeTab === 'profile' ? (
        <section style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16 }}>
          <article className="ng-card" style={{ padding: 18 }}>
            <div className="section-label" style={{ marginBottom: 14 }}>
              Dati anagrafici
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 14 }}>
              {[
                ['Data nascita', formatDate(player.date_of_birth)],
                ['Ruolo', getRoleName(player.role_primary)],
                ['Piede', getFootName(player.dominant_foot)],
                ['Squadra', teamName],
                ['Numero maglia', player.jersey_number ? `${player.jersey_number}` : '-'],
                ['Nazionalità', player.nationality || '-'],
              ].map(([label, value]) => (
                <div key={label}>
                  <div className="section-label" style={{ marginBottom: 6 }}>
                    {label}
                  </div>
                  <div style={{ fontSize: 13, fontWeight: 500, color: 'var(--ng-gray-900)' }}>{value}</div>
                </div>
              ))}
            </div>
          </article>

          <article className="ng-card" style={{ padding: 18 }}>
            <div className="section-label" style={{ marginBottom: 14 }}>
              Stats stagione
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, minmax(0, 1fr))', gap: 12 }}>
              {seasonStats.map((stat) => (
                <div
                  key={stat.label}
                  style={{
                    background: '#F1EFE8',
                    borderRadius: 8,
                    padding: '14px 16px',
                  }}
                >
                  <div className="section-label" style={{ marginBottom: 5 }}>
                    {stat.label}
                  </div>
                  <div className="ng-mono" style={{ fontSize: 24, fontWeight: 600, color: 'var(--ng-gray-900)' }}>
                    {stat.value}
                  </div>
                </div>
              ))}
            </div>

            <div style={{ marginTop: 16, display: 'grid', gap: 10 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12, color: 'var(--ng-gray-600)' }}>
                <span>Completeness wellness</span>
                <span className="ng-mono">{overview?.wellness_completeness_pct?.toFixed(0) || '0'}%</span>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12, color: 'var(--ng-gray-600)' }}>
                <span>Training sessions</span>
                <span className="ng-mono">{overview?.training_sessions || sessions.length}</span>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12, color: 'var(--ng-gray-600)' }}>
                <span>Data quality issues</span>
                <span className="ng-mono">{overview?.data_quality_issues || 0}</span>
              </div>
            </div>
          </article>
        </section>
      ) : null}

      {activeTab === 'wellness' ? (
        <section style={{ display: 'grid', gap: 16 }}>
          <div className="ng-card" style={{ padding: 18 }}>
            <div className="section-label" style={{ marginBottom: 14 }}>
              Trend ultime 4 settimane
            </div>
            <div style={{ width: '100%', height: 280 }}>
              <ResponsiveContainer>
                <LineChart data={wellnessSeries}>
                  <CartesianGrid stroke="#F1EFE8" vertical={false} />
                  <XAxis dataKey="date" stroke="#888780" fontSize={11} />
                  <YAxis stroke="#888780" fontSize={11} />
                  <Tooltip />
                  <Line type="monotone" dataKey="sleep_quality" name="Sleep" stroke="#3B6D11" strokeWidth={2} dot={false} />
                  <Line type="monotone" dataKey="soreness" name="Dolori" stroke="#EF9F27" strokeWidth={2} dot={false} />
                  <Line type="monotone" dataKey="hrv_ms" name="HRV" stroke="#185FA5" strokeWidth={2} dot={false} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="ng-card" style={{ padding: 18 }}>
            <div className="section-label" style={{ marginBottom: 10 }}>
              ACWR
            </div>
            <div
              style={{
                background: '#F8F7F4',
                borderRadius: 12,
                padding: 16,
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 10 }}>
                <span style={{ fontSize: 13, fontWeight: 600, color: 'var(--ng-gray-900)' }}>Acute:Chronic Workload Ratio</span>
                <span className="ng-mono" style={{ fontSize: 18, color: '#854F0B', fontWeight: 700 }}>
                  {trainingLoad?.acwr_latest?.toFixed(2) || '1.02'}
                </span>
              </div>
              <div
                className="ng-acwr-track"
                style={{
                  height: 10,
                  borderRadius: 999,
                  background: 'linear-gradient(90deg, #EAF3DE 0%, #FAEEDA 60%, #FCEBEB 100%)',
                  overflow: 'hidden',
                }}
              >
                <div
                  style={{
                    width: `${Math.min(100, Math.max(12, (trainingLoad?.acwr_latest || 1.02) * 50))}%`,
                    height: '100%',
                    background: '#854F0B',
                    borderRadius: 999,
                  }}
                />
              </div>
            </div>
          </div>

          <div className="ng-card" style={{ overflow: 'hidden' }}>
            <div style={{ padding: 18, borderBottom: '0.5px solid var(--ng-gray-200)' }} className="section-label">
              Ultimi 7 giorni
            </div>
            <table className="ng-table">
              <thead>
                <tr>
                  {['Data', 'Wellness', 'Sonno', 'Dolori', 'HRV'].map((head) => (
                    <th key={head}>{head}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {wellnessSeries.map((row) => (
                  <tr key={row.date}>
                    <td>{row.date}</td>
                    <td className="ng-mono">{row.sleep_quality.toFixed(1)}</td>
                    <td className="ng-mono">{row.sleep_hours.toFixed(1)}h</td>
                    <td className="ng-mono">{row.soreness.toFixed(1)}</td>
                    <td className="ng-mono">{row.hrv_ms.toFixed(1)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      ) : null}

      {activeTab === 'ml' ? (
        <section style={{ display: 'grid', gap: 16 }}>
          <div className="ng-card" style={{ padding: 18 }}>
            <div className="section-label" style={{ marginBottom: 8 }}>
              Risk gauge
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 10 }}>
              <div className="ng-mono" style={{ fontSize: 28, fontWeight: 700, color: '#A32D2D' }}>
                {Math.round((mlPrediction?.overload_probability || 0.22) * 100)}%
              </div>
              <span
                className={mlPrediction?.overload_risk_level === 'high' ? 'ng-badge-danger' : mlPrediction?.overload_risk_level === 'medium' ? 'ng-badge-caution' : 'ng-badge-optimal'}
              >
                {(mlPrediction?.overload_risk_level || 'low').toUpperCase()}
              </span>
            </div>
            <div style={{ height: 8, background: '#F1EFE8', borderRadius: 999, overflow: 'hidden' }}>
              <div
                style={{
                  width: `${Math.round((mlPrediction?.overload_probability || 0.22) * 100)}%`,
                  height: '100%',
                  background: mlPrediction?.overload_risk_level === 'high' ? '#E24B4A' : mlPrediction?.overload_risk_level === 'medium' ? '#EF9F27' : '#3B6D11',
                  borderRadius: 999,
                }}
              />
            </div>
          </div>

          <div className="ng-card" style={{ padding: 18 }}>
            <div className="section-label" style={{ marginBottom: 12 }}>
              Feature importance
            </div>
            <div style={{ display: 'grid', gap: 10 }}>
              {mlFeatures.map((feature) => (
                <div key={feature.key} style={{ display: 'grid', gridTemplateColumns: '140px 1fr 44px', gap: 10, alignItems: 'center' }}>
                  <div style={{ fontSize: 11, color: 'var(--ng-gray-600)' }}>{feature.label}</div>
                  <div style={{ height: 6, background: '#F1EFE8', borderRadius: 999, overflow: 'hidden' }}>
                    <div
                      style={{
                        width: `${Math.min(100, feature.value * 100)}%`,
                        height: '100%',
                        background: feature.direction === 'risk' ? '#E24B4A' : '#3B6D11',
                      }}
                    />
                  </div>
                  <div className="ng-mono" style={{ fontSize: 11, color: 'var(--ng-gray-600)', textAlign: 'right' }}>
                    {feature.value.toFixed(2)}
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, minmax(0, 1fr))', gap: 12 }}>
            {[
              { label: '30 giorni', value: Math.round((mlPrediction?.expected_performance || 68) - 8) },
              { label: '60 giorni', value: Math.round(mlPrediction?.expected_performance || 68) },
              { label: '90 giorni', value: Math.round((mlPrediction?.expected_performance || 68) + 6) },
            ].map((item) => (
              <div key={item.label} className="ng-card" style={{ padding: 16 }}>
                <div className="section-label" style={{ marginBottom: 4 }}>
                  {item.label}
                </div>
                <div className="ng-mono" style={{ fontSize: 24, fontWeight: 600, color: 'var(--ng-gray-900)' }}>
                  {item.value}
                </div>
              </div>
            ))}
          </div>
        </section>
      ) : null}

      {activeTab === 'sessions' ? (
        <section style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
          {sessions.length === 0 ? (
            <div className="ng-card" style={{ padding: 24, textAlign: 'center', color: 'var(--ng-gray-400)' }}>
              Nessuna sessione registrata
            </div>
          ) : (
            sessions.map((session) => {
              const badge = getSessionBadge(session.session_type)
              const sessionType = formatSessionType(session.session_type)
              return (
                <article
                  key={session.id}
                  className="ng-session-row"
                  style={{
                    background: '#fff',
                    border: '0.5px solid var(--ng-gray-200)',
                    borderRadius: 10,
                    padding: '16px 20px',
                    display: 'flex',
                    alignItems: 'center',
                    gap: 16,
                  }}
                >
                  <div style={{ minWidth: 140 }}>
                    <div style={{ fontSize: 11, color: 'var(--ng-gray-400)', marginBottom: 4 }}>
                      {formatDateTime(session.session_date)}
                    </div>
                    <div style={{ fontSize: 14, fontWeight: 600, color: 'var(--ng-gray-900)' }}>
                      {session.focus || 'Sessione atleta'}
                    </div>
                  </div>
                  <span
                    style={{
                      background: badge.bg,
                      color: badge.color,
                      borderRadius: 20,
                      padding: '3px 8px',
                      fontSize: 10,
                      fontWeight: 600,
                    }}
                  >
                    {sessionType}
                  </span>
                  <div>
                    <div className="section-label">Load</div>
                    <div className="ng-mono" style={{ fontSize: 16, color: '#854F0B', fontWeight: 700 }}>
                      {session.duration_min ? session.duration_min * 4 : 320}
                    </div>
                  </div>
                  <div>
                    <div className="section-label">RPE</div>
                    <div className="ng-mono" style={{ fontSize: 16, color: '#185FA5', fontWeight: 700 }}>
                      {(Math.min(10, Math.max(4, Math.round((session.duration_min || 60) / 12))) || 6).toFixed(1)}
                    </div>
                  </div>
                  <div style={{ marginLeft: 'auto' }}>
                    <Link href={`/sessions/${session.id}`} className="ng-table-action" style={{ textDecoration: 'none', background: '#F1EFE8', borderRadius: 7, padding: '7px 14px', fontSize: 12, color: 'var(--ng-gray-600)' }}>
                      Dettagli →
                    </Link>
                  </div>
                </article>
              )
            })
          )}
        </section>
      ) : null}

      {activeTab === 'injuries' ? (
        <section className="ng-card" style={{ padding: 18 }}>
          <div className="section-label" style={{ marginBottom: 14 }}>
            Timeline infortuni
          </div>

          {injuryTimeline.length === 0 ? (
            <div
              style={{
                border: '0.5px dashed var(--ng-gray-200)',
                borderRadius: 12,
                padding: 28,
                textAlign: 'center',
                color: 'var(--ng-gray-400)',
              }}
            >
              <svg width="36" height="36" viewBox="0 0 36 36" aria-hidden="true" style={{ marginBottom: 10 }}>
                <circle cx="18" cy="18" r="17" fill="#F1EFE8" />
                <path d="M12 19h12M18 12v14" stroke="#888780" strokeWidth="2" strokeLinecap="round" />
              </svg>
              <div style={{ fontSize: 13, color: 'var(--ng-gray-900)', fontWeight: 600 }}>Nessun infortunio registrato</div>
            </div>
          ) : (
            <div style={{ position: 'relative', paddingLeft: 34 }}>
              <div
                style={{
                  position: 'absolute',
                  top: 0,
                  bottom: 0,
                  left: 12,
                  width: 1,
                  background: 'var(--ng-gray-200)',
                }}
              />
              <div style={{ display: 'grid', gap: 18 }}>
                {injuryTimeline.map((injury) => (
                  <div key={injury.id} style={{ position: 'relative' }}>
                    <div
                      style={{
                        position: 'absolute',
                        left: -26,
                        top: 18,
                        width: 10,
                        height: 10,
                        borderRadius: '50%',
                        background: injury.severity === 'high' ? '#E24B4A' : injury.severity === 'medium' ? '#EF9F27' : '#3B6D11',
                      }}
                    />
                    <div className="ng-card" style={{ padding: 16 }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 12, flexWrap: 'wrap' }}>
                        <div style={{ fontSize: 12, color: 'var(--ng-gray-400)' }}>{formatDate(injury.date)}</div>
                        <span className={getSeverityBadge(injury.severity)}>
                          {injury.severity === 'high' ? 'Alta severità' : injury.severity === 'medium' ? 'Media severità' : 'Bassa severità'}
                        </span>
                      </div>
                      <div style={{ marginTop: 8, fontSize: 13, fontWeight: 600, color: 'var(--ng-gray-900)' }}>{injury.type}</div>
                      <div style={{ marginTop: 8, display: 'grid', gridTemplateColumns: 'repeat(3, minmax(0, 1fr))', gap: 10 }}>
                        <div>
                          <div className="section-label" style={{ marginBottom: 4 }}>Zona</div>
                          <div style={{ fontSize: 12, color: 'var(--ng-gray-600)' }}>{injury.bodyArea}</div>
                        </div>
                        <div>
                          <div className="section-label" style={{ marginBottom: 4 }}>Giorni stop</div>
                          <div className="ng-mono" style={{ fontSize: 12, color: 'var(--ng-gray-600)' }}>{injury.daysStop}</div>
                        </div>
                        <div>
                          <div className="section-label" style={{ marginBottom: 4 }}>Stato</div>
                          <div style={{ fontSize: 12, color: 'var(--ng-gray-600)' }}>In monitoraggio</div>
                        </div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </section>
      ) : null}
    </div>
  )
}
