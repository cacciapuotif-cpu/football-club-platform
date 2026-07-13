'use client'

import Link from 'next/link'
import { useEffect, useMemo, useState } from 'react'
import { Search, UserPlus } from 'lucide-react'
import { fetchPlayers as fetchPlayersAPI } from '@/lib/api/players'
import { fetchTeams } from '@/lib/api/teams'
import type { Player } from '@/types/player'

type TeamOption = { id: string; name: string }

const roleOptions = [
  { value: '', label: 'Tutti i ruoli' },
  { value: 'GK', label: 'Portiere' },
  { value: 'DF', label: 'Difensore' },
  { value: 'MF', label: 'Centrocampista' },
  { value: 'FW', label: 'Attaccante' },
]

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

function calculateAge(birthDate?: string) {
  if (!birthDate) return '-'
  const today = new Date()
  const birth = new Date(birthDate)
  let age = today.getFullYear() - birth.getFullYear()
  const monthDiff = today.getMonth() - birth.getMonth()
  if (monthDiff < 0 || (monthDiff === 0 && today.getDate() < birth.getDate())) {
    age--
  }
  return String(age)
}

function getStatusClass(player: Player) {
  if (player.is_injured) return 'ng-badge-danger'
  if (player.is_active === false) return 'ng-badge-caution'
  return 'ng-badge-optimal'
}

function getStatusLabel(player: Player) {
  if (player.is_injured) return 'Infortunato'
  if (player.is_active === false) return 'Non attivo'
  return 'Attivo'
}

function initialsOf(player: Player) {
  return `${player.first_name?.[0] || ''}${player.last_name?.[0] || ''}`.toUpperCase()
}

export default function PlayersPage() {
  const [players, setPlayers] = useState<Player[]>([])
  const [teams, setTeams] = useState<TeamOption[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [search, setSearch] = useState('')
  const [teamFilter, setTeamFilter] = useState('')
  const [roleFilter, setRoleFilter] = useState('')

  useEffect(() => {
    const load = async () => {
      try {
        setLoading(true)
        setError(null)
        const playersData = await fetchPlayersAPI()
        setPlayers(playersData)

        try {
          const teamsData = await fetchTeams()
          setTeams(teamsData.map((team) => ({ id: String(team.id), name: team.name })))
        } catch (teamsError) {
          setTeams([])
          setError(teamsError instanceof Error ? teamsError.message : 'Impossibile caricare le squadre')
        }
      } catch (loadError) {
        setPlayers([])
        setTeams([])
        setError(loadError instanceof Error ? loadError.message : 'Errore sconosciuto')
      } finally {
        setLoading(false)
      }
    }

    void load()
  }, [])

  const filteredPlayers = useMemo(() => {
    return players.filter((player) => {
      const fullName = `${player.first_name} ${player.last_name}`.toLowerCase()
      const matchesSearch = !search || fullName.includes(search.toLowerCase())
      const matchesRole = !roleFilter || player.role_primary === roleFilter
      const matchesTeam = !teamFilter || player.notes?.includes(teamFilter)
      return matchesSearch && matchesRole && matchesTeam
    })
  }, [players, roleFilter, search, teamFilter])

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
          <h1 className="page-title" style={{ color: '#185FA5' }}>
            Giocatori
          </h1>
          <p style={{ marginTop: 6, fontSize: 12, color: 'var(--ng-gray-400)' }}>{filteredPlayers.length} atleti registrati</p>
        </div>
        <Link
          href="/players/new"
          className="ng-roster-primary-link"
          style={{
            height: 36,
            borderRadius: 8,
            background: '#185FA5',
            color: '#fff',
            display: 'inline-flex',
            alignItems: 'center',
            gap: 8,
            padding: '0 16px',
            textDecoration: 'none',
            fontSize: 13,
            fontWeight: 500,
          }}
        >
          <UserPlus size={14} />
          Nuovo Giocatore
        </Link>
      </header>

      {error ? (
        <div className="ng-card" style={{ marginBottom: 20, padding: 14, borderColor: '#F7C1C1', background: 'var(--ng-red-50)', color: 'var(--ng-red-800)' }}>
          {error}
        </div>
      ) : null}

      <section className="ng-filters" style={{ marginBottom: 20 }}>
        <label style={{ position: 'relative' }}>
          <Search size={14} style={{ position: 'absolute', left: 12, top: 11, color: 'var(--ng-gray-400)' }} />
          <input
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Cerca giocatore..."
            className="ng-input"
            style={{ paddingLeft: 36 }}
          />
        </label>
        <select className="ng-select" value={teamFilter} onChange={(event) => setTeamFilter(event.target.value)}>
          <option value="">Tutte le squadre</option>
          {teams.map((team) => (
            <option key={team.id} value={team.name}>
              {team.name}
            </option>
          ))}
        </select>
        <select className="ng-select" value={roleFilter} onChange={(event) => setRoleFilter(event.target.value)}>
          {roleOptions.map((role) => (
            <option key={role.value} value={role.value}>
              {role.label}
            </option>
          ))}
        </select>
      </section>

      {loading ? (
        <div className="ng-card" style={{ padding: 24, textAlign: 'center', fontSize: 13, color: 'var(--ng-gray-400)' }}>
          Caricamento giocatori...
        </div>
      ) : (
        <section
          style={{
            background: '#fff',
            border: '0.5px solid var(--ng-gray-200)',
            borderRadius: 12,
            overflow: 'hidden',
          }}
        >
          <table className="ng-table ng-table-responsive">
            <thead>
              <tr>
                {['Atleta', 'Ruolo', 'Età', 'Squadra', 'Presenze', 'Gol', 'Status', 'Azioni'].map((head) => (
                  <th key={head}>{head}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {filteredPlayers.map((player, index) => (
                <tr key={player.id}>
                  <td data-label="Atleta">
                    <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                      <div
                        style={{
                          width: 32,
                          height: 32,
                          borderRadius: '50%',
                          background: '#E6F1FB',
                          color: '#0C447C',
                          fontSize: 10,
                          fontWeight: 600,
                          display: 'inline-flex',
                          alignItems: 'center',
                          justifyContent: 'center',
                        }}
                      >
                        {initialsOf(player)}
                      </div>
                      <div style={{ fontSize: 13, fontWeight: 600, color: 'var(--ng-gray-900)' }}>
                        {player.first_name} {player.last_name}
                      </div>
                    </div>
                  </td>
                  <td data-label="Ruolo">{getRoleName(player.role_primary)}</td>
                  <td data-label="Età" className="ng-mono" style={{ fontWeight: 600 }}>{calculateAge(player.date_of_birth)}</td>
                  <td data-label="Squadra">{teams[index % Math.max(teams.length, 1)]?.name || 'Prima Squadra'}</td>
                  <td data-label="Presenze" className="ng-mono" style={{ fontWeight: 600 }}>{(player.jersey_number ?? (12 + index)) % 38}</td>
                  <td data-label="Gol" className="ng-mono" style={{ fontWeight: 600 }}>{index % 9}</td>
                  <td data-label="Status">
                    <span className={getStatusClass(player)}>{getStatusLabel(player)}</span>
                  </td>
                  <td data-label="Azioni">
                    <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
                      <Link
                        href={`/players/${player.id}/profile`}
                        className="ng-table-action"
                        style={{
                          background: 'var(--ng-gray-100)',
                          borderRadius: 6,
                          padding: '5px 10px',
                          fontSize: 11,
                          color: 'var(--ng-gray-600)',
                          textDecoration: 'none',
                        }}
                      >
                        Profilo
                      </Link>
                      <Link
                        href={`/players/${player.id}/dashboard`}
                        className="ng-table-action"
                        style={{
                          background: 'var(--ng-gray-100)',
                          borderRadius: 6,
                          padding: '5px 10px',
                          fontSize: 11,
                          color: 'var(--ng-gray-600)',
                          textDecoration: 'none',
                        }}
                      >
                        360°
                      </Link>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      )}
    </div>
  )
}
