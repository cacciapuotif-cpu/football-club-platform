'use client'

import { useEffect, useState } from 'react'
import { AthleteReadinessSurface } from '@/components/readiness/AthleteReadinessSurface'
import { http } from '@/lib/http'
import type { PlayerBasic } from '@/types/player'

export function InsightsReadinessPanel() {
  const [players, setPlayers] = useState<PlayerBasic[]>([])
  const [selectedId, setSelectedId] = useState('')

  useEffect(() => {
    const controller = new AbortController()
    http.get<PlayerBasic[]>('/players', {
      params: { limit: 300, is_active: true },
      signal: controller.signal,
    })
      .then((response) => {
        const received = Array.isArray(response.data) ? response.data : []
        setPlayers(received)
        setSelectedId(received[0]?.id ?? '')
      })
      .catch(() => setPlayers([]))
    return () => controller.abort()
  }, [])

  const selected = players.find((player) => player.id === selectedId)

  return (
    <section id="readiness" aria-labelledby="readiness-title" className="rounded-xl border border-[#D3D1C7] bg-[#F8F7F4] p-5">
      <div className="mb-4 flex flex-wrap items-end justify-between gap-3">
        <div>
          <h2 id="readiness-title" className="text-lg font-semibold text-[#1A1917]">Readiness e proiezione</h2>
          <p className="mt-1 text-sm text-[#5F5E5A]">La vista ML onesta: proiezioni solo dopo un backtest superato.</p>
        </div>
        <select className="ng-select min-w-64" value={selectedId} onChange={(event) => setSelectedId(event.target.value)}>
          {players.length === 0 ? <option value="">Nessun atleta disponibile</option> : null}
          {players.map((player) => <option key={player.id} value={player.id}>{player.first_name} {player.last_name}</option>)}
        </select>
      </div>
      {selected ? (
        <AthleteReadinessSurface
          playerId={selected.id}
          athleteName={`${selected.first_name} ${selected.last_name}`}
          className="max-w-3xl"
        />
      ) : <AthleteReadinessSurface className="max-w-3xl" />}
    </section>
  )
}
