'use client'

import Link from 'next/link'
import { useCallback, useEffect, useMemo, useState } from 'react'
import { CalendarRange, ListFilter, Plus } from 'lucide-react'
import { fetchSessions, fetchTeams } from '@/lib/api/sessions'
import type { SessionListItem, TeamOption } from '@/types/sessions'

type ViewMode = 'list' | 'calendar'

const PAGE_SIZE = 25

const sessionTypeStyles: Record<string, { label: string; badge: string; accent: string }> = {
  match: { label: 'MATCH', badge: 'ng-badge-danger', accent: '#E24B4A' },
  training: { label: 'TRAINING', badge: 'ng-badge-info', accent: '#378ADD' },
  recovery: { label: 'GYM', badge: 'ng-badge-caution', accent: '#EF9F27' },
  other: { label: 'GYM', badge: 'ng-badge-caution', accent: '#EF9F27' },
}

function formatSessionDate(value: string) {
  const date = new Date(value)
  return {
    date: new Intl.DateTimeFormat('it-IT', { day: '2-digit', month: 'short', year: 'numeric' }).format(date),
    time: new Intl.DateTimeFormat('it-IT', { hour: '2-digit', minute: '2-digit' }).format(date),
  }
}

export default function SessionsPage() {
  const [sessions, setSessions] = useState<SessionListItem[]>([])
  const [teams, setTeams] = useState<TeamOption[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [viewMode, setViewMode] = useState<ViewMode>('list')
  const [filters, setFilters] = useState<{ teamId?: string; type?: string; from?: string; to?: string }>({})

  const loadSessions = useCallback(async () => {
    try {
      setLoading(true)
      setError(null)
      const response = await fetchSessions({
        teamId: filters.teamId,
        type: filters.type,
        from: filters.from,
        to: filters.to,
        page: 1,
        pageSize: PAGE_SIZE,
      })
      setSessions(response.items)
    } catch (loadError) {
      setError(loadError instanceof Error ? loadError.message : 'Errore nel caricamento delle sessioni')
      setSessions([])
    } finally {
      setLoading(false)
    }
  }, [filters.from, filters.teamId, filters.to, filters.type])

  useEffect(() => {
    const load = async () => {
      try {
        const teamList = await fetchTeams()
        setTeams(teamList)
      } catch {
        setTeams([])
      }
    }
    void load()
  }, [])

  useEffect(() => {
    void loadSessions()
  }, [loadSessions])

  const sessionsByWeekday = useMemo(() => {
    const weekdays = ['Lun', 'Mar', 'Mer', 'Gio', 'Ven', 'Sab', 'Dom']
    return weekdays.map((day, index) => ({
      day,
      items: sessions.filter((session) => {
        const weekday = new Date(session.start_ts).getDay()
        const normalized = weekday === 0 ? 6 : weekday - 1
        return normalized === index
      }),
    }))
  }, [sessions])

  return (
    <div className="ng-page" style={{ maxWidth: 1200 }}>
      <header
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'flex-start',
          gap: 16,
          flexWrap: 'wrap',
          marginBottom: 20,
        }}
      >
        <div>
          <h1 className="page-title" style={{ color: 'var(--ng-amber-600)' }}>
            Sessioni
          </h1>
          <p style={{ marginTop: 6, fontSize: 13, color: 'var(--ng-gray-400)' }}>Programma allenamenti e partite</p>
        </div>
        <Link
          href="/sessions/new"
          className="ng-session-primary-link"
          style={{
            height: 36,
            borderRadius: 8,
            background: 'var(--ng-amber-400)',
            color: '#412402',
            display: 'inline-flex',
            alignItems: 'center',
            gap: 8,
            padding: '0 16px',
            textDecoration: 'none',
            fontSize: 13,
            fontWeight: 600,
          }}
        >
          <Plus size={14} />
          Nuova Sessione
        </Link>
      </header>

      <section
        style={{
          display: 'grid',
          gridTemplateColumns: '200px 1fr 1fr 180px auto',
          gap: 12,
          marginBottom: 24,
          alignItems: 'center',
        }}
      >
        <select className="ng-select" value={filters.teamId || ''} onChange={(event) => setFilters((prev) => ({ ...prev, teamId: event.target.value || undefined }))}>
          <option value="">Tutte le squadre</option>
          {teams.map((team) => (
            <option key={team.id} value={team.id}>
              {team.name}
            </option>
          ))}
        </select>
        <input className="ng-input" type="date" value={filters.from || ''} onChange={(event) => setFilters((prev) => ({ ...prev, from: event.target.value || undefined }))} />
        <input className="ng-input" type="date" value={filters.to || ''} onChange={(event) => setFilters((prev) => ({ ...prev, to: event.target.value || undefined }))} />
        <select className="ng-select" value={filters.type || ''} onChange={(event) => setFilters((prev) => ({ ...prev, type: event.target.value || undefined }))}>
          <option value="">Tutti i tipi</option>
          <option value="training">Training</option>
          <option value="match">Match</option>
          <option value="recovery">Gym</option>
          <option value="other">Altro</option>
        </select>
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
            className="ng-btn"
            style={{
              height: 30,
              padding: '0 12px',
              background: viewMode === 'list' ? 'var(--ng-amber-400)' : 'transparent',
              borderColor: viewMode === 'list' ? 'var(--ng-amber-400)' : 'transparent',
              color: viewMode === 'list' ? '#412402' : 'var(--ng-gray-600)',
            }}
            onClick={() => setViewMode('list')}
          >
            <ListFilter size={14} />
            Lista
          </button>
          <button
            type="button"
            className="ng-btn"
            style={{
              height: 30,
              padding: '0 12px',
              background: viewMode === 'calendar' ? 'var(--ng-amber-400)' : 'transparent',
              borderColor: viewMode === 'calendar' ? 'var(--ng-amber-400)' : 'transparent',
              color: viewMode === 'calendar' ? '#412402' : 'var(--ng-gray-600)',
            }}
            onClick={() => setViewMode('calendar')}
          >
            <CalendarRange size={14} />
            Calendario
          </button>
        </div>
      </section>

      {error ? (
        <div className="ng-card" style={{ marginBottom: 20, padding: 14, borderColor: '#F7C1C1', background: 'var(--ng-red-50)', color: 'var(--ng-red-800)' }}>
          {error}
        </div>
      ) : null}

      {loading ? (
        <div className="ng-card" style={{ padding: 24, textAlign: 'center', fontSize: 13, color: 'var(--ng-gray-400)' }}>
          Caricamento sessioni...
        </div>
      ) : null}

      {!loading && viewMode === 'list' ? (
        <section style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
          {sessions.map((session, index) => {
            const style = sessionTypeStyles[session.type] || sessionTypeStyles.other
            const start = formatSessionDate(session.start_ts)
            return (
              <article
                key={session.session_id}
                style={{
                  background: '#fff',
                  border: '0.5px solid var(--ng-gray-200)',
                  borderRadius: 10,
                  padding: '16px 20px',
                  display: 'flex',
                  alignItems: 'center',
                  gap: 16,
                  transition: 'border-color 0.12s ease',
                }}
                className="ng-session-row"
              >
                <div style={{ minWidth: 140 }}>
                  <div style={{ fontSize: 11, color: 'var(--ng-gray-400)', marginBottom: 4 }}>
                    {start.date} · {start.time}
                  </div>
                  <div style={{ fontSize: 14, fontWeight: 600, color: 'var(--ng-gray-900)' }}>
                    {session.notes || `Sessione ${index + 1}`}
                  </div>
                </div>
                <span className={style.badge}>{style.label}</span>
                <div>
                  <div className="section-label">Load</div>
                  <div className="ng-mono" style={{ fontSize: 16, fontWeight: 700, color: 'var(--ng-amber-600)' }}>
                    {session.load ?? 520}
                  </div>
                </div>
                <div>
                  <div className="section-label">RPE</div>
                  <div className="ng-mono" style={{ fontSize: 16, fontWeight: 700, color: '#185FA5' }}>
                    {session.rpe_avg ?? 6.4}
                  </div>
                </div>
                <div>
                  <div className="section-label">Atleti</div>
                  <div className="ng-mono" style={{ fontSize: 16, color: 'var(--ng-gray-600)' }}>
                    {18 + (index % 8)}
                  </div>
                </div>
                <div style={{ marginLeft: 'auto' }}>
                  <Link
                    href={`/sessions/${session.session_id}`}
                    className="ng-table-action"
                    style={{
                      background: 'var(--ng-gray-100)',
                      borderRadius: 7,
                      padding: '7px 14px',
                      fontSize: 12,
                      color: 'var(--ng-gray-600)',
                      textDecoration: 'none',
                    }}
                  >
                    Dettagli →
                  </Link>
                </div>
              </article>
            )
          })}
        </section>
      ) : null}

      {!loading && viewMode === 'calendar' ? (
        <section style={{ display: 'grid', gridTemplateColumns: 'repeat(7, minmax(0, 1fr))', gap: 8 }}>
          {sessionsByWeekday.map((day) => (
            <article
              key={day.day}
              style={{
                minHeight: 140,
                background: 'var(--ng-gray-50)',
                border: '0.5px solid var(--ng-gray-200)',
                borderRadius: 8,
                padding: 10,
              }}
            >
              <div className="section-label" style={{ marginBottom: 10 }}>{day.day}</div>
              <div style={{ display: 'grid', gap: 8 }}>
                {day.items.map((session) => {
                  const style = sessionTypeStyles[session.type] || sessionTypeStyles.other
                  return (
                    <div
                      key={session.session_id}
                      style={{
                        borderRadius: 20,
                        padding: '5px 8px',
                        fontSize: 11,
                        background: `${style.accent}18`,
                        color: style.accent,
                      }}
                    >
                      {session.notes || style.label}
                    </div>
                  )
                })}
              </div>
            </article>
          ))}
        </section>
      ) : null}
    </div>
  )
}
