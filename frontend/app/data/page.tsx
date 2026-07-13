'use client'

import { useEffect, useMemo, useState } from 'react'
import Link from 'next/link'
import { Search } from 'lucide-react'
import { PlayerSummary as Player } from '@/types/player'
import { API_URL } from '@/lib/api'

import { getAccessToken } from '@/lib/auth/session'
function getRoleName(role: string) {
  return (
    {
      GK: 'Portiere',
      DF: 'Difensore',
      MF: 'Centrocampista',
      FW: 'Attaccante',
    }[role] || role
  )
}

export default function DataPage() {
  const [players, setPlayers] = useState<Player[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [searchQuery, setSearchQuery] = useState('')
  const [roleFilter, setRoleFilter] = useState<string>('')

  useEffect(() => {
    void fetchPlayers()
  }, [])

  const fetchPlayers = async () => {
    try {
      setLoading(true)
      const token = getAccessToken()
      const headers: HeadersInit = { 'Content-Type': 'application/json' }

      if (process.env.NEXT_PUBLIC_SKIP_AUTH !== 'true' && token) {
        headers['Authorization'] = `Bearer ${token}`
      }

      const response = await fetch(`${API_URL}/players`, { headers })
      if (!response.ok) {
        throw new Error('Errore nel caricamento dei giocatori')
      }

      const data = await response.json()
      setPlayers(data)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Errore sconosciuto')
    } finally {
      setLoading(false)
    }
  }

  const filteredPlayers = useMemo(() => {
    return players.filter((player) => {
      const matchesSearch =
        searchQuery === '' || `${player.first_name} ${player.last_name}`.toLowerCase().includes(searchQuery.toLowerCase())
      const matchesRole = roleFilter === '' || player.role_primary === roleFilter
      return matchesSearch && matchesRole && player.is_active
    })
  }, [players, roleFilter, searchQuery])

  if (loading) {
    return (
      <div className="ng-page" style={{ maxWidth: 1200, padding: '28px 32px' }}>
        <div className="ng-card" style={{ padding: 28, textAlign: 'center', color: 'var(--ng-gray-400)' }}>
          Caricamento data views...
        </div>
      </div>
    )
  }

  return (
    <div className="ng-page" style={{ maxWidth: 1200, padding: '28px 32px' }}>
      <header style={{ marginBottom: 24 }}>
        <h1 className="page-title">Data Views</h1>
        <p style={{ marginTop: 6, fontSize: 13, color: 'var(--ng-gray-400)' }}>
          Seleziona un atleta per aprire il dataset storico wellness e performance.
        </p>
      </header>

      {error ? (
        <div className="ng-card" style={{ padding: 14, marginBottom: 20, borderColor: '#F7C1C1', background: '#FCEBEB', color: '#791F1F' }}>
          {error}
        </div>
      ) : null}

      <section className="ng-card" style={{ padding: 16, marginBottom: 18 }}>
        <div style={{ display: 'grid', gridTemplateColumns: 'minmax(0, 1fr) 220px', gap: 12 }}>
          <label style={{ position: 'relative' }}>
            <Search size={14} style={{ position: 'absolute', left: 12, top: 11, color: 'var(--ng-gray-400)' }} />
            <input
              type="text"
              placeholder="Cerca atleta..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="ng-input"
              style={{ paddingLeft: 36 }}
            />
          </label>
          <select className="ng-select" value={roleFilter} onChange={(e) => setRoleFilter(e.target.value)}>
            <option value="">Tutti i ruoli</option>
            <option value="GK">Portiere</option>
            <option value="DF">Difensore</option>
            <option value="MF">Centrocampista</option>
            <option value="FW">Attaccante</option>
          </select>
        </div>
      </section>

      <div className="ng-card" style={{ padding: 14, marginBottom: 18, background: '#E6F1FB', borderColor: '#BFD8F3' }}>
        <span style={{ fontSize: 12, color: '#0C447C' }}>
          <strong>{filteredPlayers.length}</strong> atleti disponibili nel data layer
          {(searchQuery || roleFilter) && ' (filtrati)'}
        </span>
      </div>

      {filteredPlayers.length === 0 ? (
        <div className="ng-card" style={{ padding: 28, textAlign: 'center' }}>
          <div style={{ fontSize: 13, color: 'var(--ng-gray-900)', fontWeight: 600 }}>Nessun giocatore trovato</div>
          <button
            type="button"
            onClick={() => {
              setSearchQuery('')
              setRoleFilter('')
            }}
            style={{ marginTop: 10, border: 0, background: 'transparent', color: '#185FA5', fontSize: 12, cursor: 'pointer' }}
          >
            Rimuovi filtri
          </button>
        </div>
      ) : (
        <section style={{ display: 'grid', gridTemplateColumns: 'repeat(3, minmax(0, 1fr))', gap: 16 }}>
          {filteredPlayers.map((player) => (
            <article key={player.id} className="ng-card" style={{ padding: 18 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 12, marginBottom: 14 }}>
                <div>
                  <div style={{ fontSize: 15, fontWeight: 600, color: '#1A1917' }}>
                    {player.first_name} {player.last_name}
                  </div>
                  <div style={{ marginTop: 4, fontSize: 12, color: '#888780' }}>{getRoleName(player.role_primary)}</div>
                </div>
                <div
                  style={{
                    width: 40,
                    height: 40,
                    borderRadius: '50%',
                    background: '#E6F1FB',
                    color: '#0C447C',
                    display: 'inline-flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    fontSize: 14,
                    fontWeight: 700,
                  }}
                >
                  {player.jersey_number || '•'}
                </div>
              </div>
              <Link href={`/data/player/${player.id}`} className="ng-btn ng-btn-primary" style={{ width: '100%', justifyContent: 'center', textDecoration: 'none' }}>
                Visualizza dataset
              </Link>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8, marginTop: 10 }}>
                <Link href={`/players/${player.id}`} className="ng-btn" style={{ justifyContent: 'center', textDecoration: 'none' }}>
                  Profilo
                </Link>
                <Link href={`/players/${player.id}/wellness`} className="ng-btn" style={{ justifyContent: 'center', textDecoration: 'none' }}>
                  Wellness
                </Link>
              </div>
            </article>
          ))}
        </section>
      )}
    </div>
  )
}
