'use client'

import { useEffect, useMemo, useState } from 'react'
import type { PlayerBasic as Player } from '@/types/player'
import { AthleteReadinessSurface } from '@/components/readiness/AthleteReadinessSurface'
import { http } from '@/lib/http'

export default function MLPredictivePage() {
  const [players, setPlayers] = useState<Player[]>([])
  const [selectedPlayerId, setSelectedPlayerId] = useState('')
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const load = async () => {
      try {
        const playersResponse = await http.get<Player[]>('/players', { params: { limit: 25 } })
        const playerList = playersResponse.data || []
        setPlayers(playerList)
        setSelectedPlayerId(playerList[0]?.id || '')
      } catch (loadError) {
        setError(loadError instanceof Error ? loadError.message : 'Errore nel caricamento')
      }
    }
    void load()
  }, [])

  const selectedPlayer = useMemo(
    () => players.find((player) => String(player.id) === String(selectedPlayerId)),
    [players, selectedPlayerId],
  )

  return (
    <div className="ng-page">
      <header style={{ display: 'flex', justifyContent: 'space-between', gap: 16, flexWrap: 'wrap', marginBottom: 24 }}>
        <div>
          <h1 className="page-title" style={{ color: 'var(--ng-green-600)' }}>ML Predittivo</h1>
          <p style={{ marginTop: 6, fontSize: 13, color: 'var(--ng-gray-400)' }}>
            Le proiezioni vengono mostrate solo dopo un backtest superato.
          </p>
        </div>
        <select className="ng-select" value={selectedPlayerId} onChange={(event) => setSelectedPlayerId(event.target.value)} style={{ minWidth: 260 }}>
          {players.length === 0 ? <option value="">Nessun atleta disponibile</option> : null}
          {players.map((player) => (
            <option key={player.id} value={player.id}>
              {player.first_name} {player.last_name}
            </option>
          ))}
        </select>
      </header>

      {error ? (
        <div className="ng-card" style={{ marginBottom: 20, padding: 14, borderColor: '#F7C1C1', background: 'var(--ng-red-50)', color: 'var(--ng-red-800)' }}>
          {error}
        </div>
      ) : null}

      {selectedPlayer ? (
        <AthleteReadinessSurface
          playerId={String(selectedPlayer.id)}
          athleteName={`${selectedPlayer.first_name} ${selectedPlayer.last_name}`}
          className="max-w-3xl"
        />
      ) : (
        <AthleteReadinessSurface className="max-w-3xl" />
      )}
    </div>
  )
}
