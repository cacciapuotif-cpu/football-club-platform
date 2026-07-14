'use client'

/**
 * Monitoring & advice board: team risk overview from the heuristic engine,
 * with per-player actionable recommendations and team comparison.
 */

import { useCallback, useEffect, useState } from 'react'
import {
  getPlayerRecommendations,
  getTeamRisk,
  type PlayerRecommendations,
  type PlayerRisk,
  type TeamRiskOverview,
} from '@/lib/api/monitoring'
import { AlertTriangle, CheckCircle2, ChevronDown, ChevronUp, Info, Lightbulb } from 'lucide-react'

const LEVEL_STYLES: Record<string, { badge: string; label: string }> = {
  high: { badge: 'bg-red-600 text-white', label: 'Alto' },
  caution: { badge: 'bg-yellow-500 text-white', label: 'Attenzione' },
  ok: { badge: 'bg-green-600 text-white', label: 'Ok' },
}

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
  const [overview, setOverview] = useState<TeamRiskOverview | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [expanded, setExpanded] = useState<string | null>(null)
  const [recommendations, setRecommendations] = useState<Record<string, PlayerRecommendations>>({})
  const [recLoading, setRecLoading] = useState<string | null>(null)
  const [onlyFlagged, setOnlyFlagged] = useState(true)

  useEffect(() => {
    getTeamRisk()
      .then(setOverview)
      .catch((err) => {
        console.error('Error loading team risk:', err)
        setError('Errore nel caricamento del monitoraggio')
      })
      .finally(() => setLoading(false))
  }, [])

  const toggle = useCallback(
    async (player: PlayerRisk) => {
      if (expanded === player.player_id) {
        setExpanded(null)
        return
      }
      setExpanded(player.player_id)
      if (!recommendations[player.player_id]) {
        setRecLoading(player.player_id)
        try {
          const recs = await getPlayerRecommendations(player.player_id)
          setRecommendations((current) => ({ ...current, [player.player_id]: recs }))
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
  if (error || !overview) {
    return <div className="p-8 text-red-600">{error ?? 'Nessun dato'}</div>
  }

  const players = onlyFlagged
    ? overview.players.filter((p) => p.level !== 'ok')
    : overview.players

  return (
    <div className="p-6 max-w-5xl mx-auto">
      <div className="flex items-center gap-3 mb-1">
        <Lightbulb className="w-7 h-7 text-yellow-500" />
        <h1 className="text-2xl font-bold">Consigli & Monitoraggio</h1>
      </div>
      <p className="text-sm text-gray-500 mb-4">{overview.disclaimer}</p>

      <div className="flex items-center gap-4 mb-6">
        <div className="flex gap-3">
          <span className="px-3 py-1 rounded-full bg-red-100 text-red-800 text-sm font-medium">
            Alto: {overview.high}
          </span>
          <span className="px-3 py-1 rounded-full bg-yellow-100 text-yellow-800 text-sm font-medium">
            Attenzione: {overview.caution}
          </span>
          <span className="px-3 py-1 rounded-full bg-gray-100 text-gray-700 text-sm font-medium">
            Valutati: {overview.players_assessed}
          </span>
        </div>
        <label className="ml-auto flex items-center gap-2 text-sm text-gray-600">
          <input
            type="checkbox"
            checked={onlyFlagged}
            onChange={(e) => setOnlyFlagged(e.target.checked)}
          />
          Solo giocatori con segnali
        </label>
      </div>

      {players.length === 0 && (
        <div className="flex items-center gap-2 p-4 rounded-lg border border-green-200 bg-green-50 text-green-800">
          <CheckCircle2 className="w-5 h-5" />
          Nessun giocatore con segnali di attenzione.
        </div>
      )}

      <div className="space-y-3">
        {players.map((player) => {
          const style = LEVEL_STYLES[player.level] ?? LEVEL_STYLES.ok
          const isOpen = expanded === player.player_id
          const recs = recommendations[player.player_id]
          return (
            <div key={player.player_id} className="border rounded-lg bg-white shadow-sm">
              <button
                onClick={() => toggle(player)}
                className="w-full flex items-center gap-3 p-4 text-left"
              >
                <span className={`px-2 py-0.5 rounded text-xs font-semibold ${style.badge}`}>
                  {style.label}
                </span>
                <span className="font-semibold">{player.player_name}</span>
                <span className="text-sm text-gray-500">
                  score {player.score} · {player.data_sessions} sessioni
                  {player.last_data_date ? ` · ultimo dato ${player.last_data_date}` : ''}
                </span>
                <span className="ml-auto">
                  {isOpen ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
                </span>
              </button>

              {isOpen && (
                <div className="border-t px-4 py-4 space-y-4">
                  {recLoading === player.player_id && (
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

                  {player.rules.some((r) => r.triggered) && (
                    <div>
                      <h3 className="text-sm font-semibold text-gray-700 mb-2 flex items-center gap-1">
                        <AlertTriangle className="w-4 h-4 text-yellow-600" /> Regole attivate
                      </h3>
                      <ul className="space-y-1 text-sm text-gray-700">
                        {player.rules.filter((r) => r.triggered).map((r) => (
                          <li key={r.rule}>
                            <span className="font-medium">{r.description}:</span> {r.detail}
                          </li>
                        ))}
                      </ul>
                    </div>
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
