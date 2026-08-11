'use client'

/**
 * Monitoring & advice board backed by honest readiness, with the existing
 * recommendation drill-down preserved as progressive disclosure.
 */

import { useCallback, useEffect, useState } from 'react'
import {
  getPlayerRecommendations,
  type PlayerRecommendations,
} from '@/lib/api/monitoring'
import { ChevronDown, ChevronUp, Info, Lightbulb } from 'lucide-react'
import { http } from '@/lib/http'
import type { PlayerBasic } from '@/types/player'
import { AthleteReadinessSurface } from '@/components/readiness/AthleteReadinessSurface'
import Link from 'next/link'

const PRIORITY_STYLES: Record<string, string> = {
  high: 'border-red-300 bg-red-50',
  medium: 'border-yellow-300 bg-yellow-50',
  low: 'border-blue-200 bg-blue-50',
  info: 'border-green-200 bg-green-50',
}

const METRIC_LABELS: Record<string, string> = {
  total_distance: 'Distanza (km)',
  top_speed: 'Vel. max (km/h)',
  hsr: 'Alta intensità (m)',
  touches_per_min: 'Tocchi/min',
  work_rate: 'Work rate (m/min)',
}

export default function MonitoringPage() {
  const [players, setPlayers] = useState<PlayerBasic[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [expanded, setExpanded] = useState<string | null>(null)
  const [recommendations, setRecommendations] = useState<Record<string, PlayerRecommendations>>({})
  const [recLoading, setRecLoading] = useState<string | null>(null)

  useEffect(() => {
    http.get<PlayerBasic[]>('/players', { params: { limit: 300, is_active: true } })
      .then((response) => setPlayers(response.data))
      .catch((err) => {
        console.error('Error loading roster:', err)
        setError('Errore nel caricamento del monitoraggio')
      })
      .finally(() => setLoading(false))
  }, [])

  const toggle = useCallback(
    async (player: PlayerBasic) => {
      if (expanded === player.id) {
        setExpanded(null)
        return
      }
      setExpanded(player.id)
      if (!recommendations[player.id]) {
        setRecLoading(player.id)
        try {
          const recs = await getPlayerRecommendations(player.id)
          setRecommendations((current) => ({ ...current, [player.id]: recs }))
        } catch (err) {
          console.error('Error loading recommendations:', err)
        } finally {
          setRecLoading(null)
        }
      }
    },
    [expanded, recommendations],
  )

  if (loading) {
    return <div className="p-8 text-gray-500">Caricamento monitoraggio…</div>
  }
  if (error) {
    return <div className="p-8 text-red-600">{error ?? 'Nessun dato'}</div>
  }

  return (
    <div className="p-6 max-w-5xl mx-auto">
      <Link href="/#feed" className="mb-4 inline-block text-sm font-medium text-[#185FA5]">← Insights</Link>
      <div className="flex items-center gap-3 mb-1">
        <Lightbulb className="w-7 h-7 text-yellow-500" />
        <h1 className="text-2xl font-bold">Insights · Consigli e confronto</h1>
      </div>
      <p className="text-sm text-gray-500 mb-6">
        Stato e fattori arrivano dal BFF; i consigli restano disponibili nel dettaglio.
      </p>

      {players.length === 0 && (
        <div className="p-4 rounded-lg border border-gray-200 bg-gray-50 text-gray-700">
          Nessun atleta disponibile.
        </div>
      )}

      <div className="space-y-3">
        {players.map((player) => {
          const isOpen = expanded === player.id
          const recs = recommendations[player.id]
          return (
            <div key={player.id} className="border rounded-lg bg-white p-4 shadow-sm">
              <AthleteReadinessSurface
                playerId={player.id}
                athleteName={`${player.first_name} ${player.last_name}`}
              />
              <button
                onClick={() => toggle(player)}
                className="mt-3 w-full flex items-center gap-3 rounded-lg border border-gray-200 p-3 text-left focus:outline-none focus:ring-2 focus:ring-blue-600"
                aria-expanded={isOpen}
              >
                <span className="font-semibold">Consigli e confronto squadra</span>
                <span className="ml-auto">
                  {isOpen ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
                </span>
              </button>

              {isOpen && (
                <div className="border-t px-4 py-4 space-y-4">
                  {recLoading === player.id && (
                    <div className="text-sm text-gray-500">Caricamento consigli…</div>
                  )}

                  {recs && (
                    <>
                      <div>
                        <h3 className="text-sm font-semibold text-gray-700 mb-2 flex items-center gap-1">
                          <Lightbulb className="w-4 h-4 text-yellow-500" /> Consigli
                        </h3>
                        <div className="space-y-2">
                          {recs.recommendations.map((rec, i) => (
                            <div
                              key={i}
                              className={`border rounded-lg p-3 ${PRIORITY_STYLES[rec.priority] ?? 'border-gray-200'}`}
                            >
                              <div className="text-sm font-medium text-gray-900">
                                {rec.message}
                              </div>
                              <div className="mt-1 text-xs text-gray-600">
                                <strong>Per il coach:</strong> {rec.coach_note}
                              </div>
                              <div className="mt-1 text-xs text-gray-400 flex items-center gap-1">
                                <Info className="w-3 h-3" /> {rec.evidence}
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>

                      {Object.keys(recs.team_comparison).length > 0 && (
                        <div>
                          <h3 className="text-sm font-semibold text-gray-700 mb-2">
                            Confronto con la squadra (mediane)
                          </h3>
                          <div className="overflow-x-auto">
                            <table className="text-sm w-full">
                              <thead>
                                <tr className="text-left text-gray-500">
                                  <th className="py-1 pr-4">Metrica</th>
                                  <th className="py-1 pr-4">Giocatore</th>
                                  <th className="py-1 pr-4">Squadra</th>
                                  <th className="py-1">Rapporto</th>
                                </tr>
                              </thead>
                              <tbody>
                                {Object.entries(recs.team_comparison).map(([metric, c]) => (
                                  <tr key={metric} className="border-t">
                                    <td className="py-1 pr-4">{METRIC_LABELS[metric] ?? metric}</td>
                                    <td className="py-1 pr-4 font-medium">{c.player}</td>
                                    <td className="py-1 pr-4">{c.team_median}</td>
                                    <td className={`py-1 font-medium ${c.ratio !== null && c.ratio < 0.85 ? 'text-red-600' : 'text-green-700'}`}>
                                      {c.ratio !== null ? `${Math.round(c.ratio * 100)}%` : 'n/d'}
                                    </td>
                                  </tr>
                                ))}
                              </tbody>
                            </table>
                          </div>
                        </div>
                      )}
                    </>
                  )}

                </div>
              )}
            </div>
          )
        })}
      </div>
    </div>
  )
}
