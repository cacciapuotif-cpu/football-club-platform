'use client'

import { useEffect, useState } from 'react'
import { resolveApiUrl } from '@/lib/api'
import ProgressRadar from '@/components/ml/ProgressRadar'
import ProgressSparkline from '@/components/ml/ProgressSparkline'
import MLPredictiveGuideModal from '@/components/ml/MLPredictiveGuideModal'
import { PlayerBasic as Player } from '@/types/player'

interface ModelCard {
  framework: string
  version: string
  training_date: string
  features: string[]
  metrics: Record<string, number>
  description: string
}

interface ProgressScore {
  window_days: number
  score: number
  trend: string
  features: Record<string, number>
}

interface ExplainabilityData {
  sleep_quality: number
  stress: number
  fatigue: number
  training_consistency: number
}

interface ProgressResponse {
  player_id: string
  windows: Record<string, ProgressScore>
  injury_risk?: number
  explainability?: ExplainabilityData
}

interface PredictionResponse {
  player_id: string
  prediction_date: string
  progress_score_30d: number
  progress_score_60d: number
  progress_score_90d: number
  injury_risk?: number
  explainability?: ExplainabilityData
}

export default function MLPredictivePage() {
  const [players, setPlayers] = useState<Player[]>([])
  const [selectedPlayerId, setSelectedPlayerId] = useState<string>('')
  const [modelCard, setModelCard] = useState<ModelCard | null>(null)
  const [progress, setProgress] = useState<ProgressResponse | null>(null)
  const [prediction, setPrediction] = useState<PredictionResponse | null>(null)
  const [loading, setLoading] = useState(false)
  const [loadingModelCard, setLoadingModelCard] = useState(false)
  const [loadingProgress, setLoadingProgress] = useState(false)
  const [loadingPrediction, setLoadingPrediction] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [showGuide, setShowGuide] = useState(false)

  useEffect(() => {
    fetchPlayers()
    fetchModelCard()
  }, [])

  useEffect(() => {
    if (selectedPlayerId) {
      fetchProgress()
      fetchPrediction()
    } else {
      setProgress(null)
      setPrediction(null)
    }
  }, [selectedPlayerId])

  const fetchPlayers = async () => {
    try {
      setLoading(true)
      const response = await fetch(resolveApiUrl('/players?limit=25'))
      if (!response.ok) throw new Error('Errore nel caricamento dei giocatori')
      const data = await response.json()
      setPlayers(data.items || data || [])
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Errore sconosciuto')
    } finally {
      setLoading(false)
    }
  }

  const fetchModelCard = async () => {
    try {
      setLoadingModelCard(true)
      const response = await fetch(resolveApiUrl('/ml/model-card', { versioned: false }))
      if (!response.ok) {
        if (response.status === 503) {
          setError('Nessun modello ML caricato. Esegui scripts/train_pytorch.py')
        }
        throw new Error('Errore nel caricamento del model card')
      }
      const data = await response.json()
      setModelCard(data)
    } catch (err) {
      console.error('Error fetching model card:', err)
      // Non bloccare l'intera pagina se il model card non è disponibile
    } finally {
      setLoadingModelCard(false)
    }
  }

  const fetchProgress = async () => {
    try {
      setLoadingProgress(true)
      setError(null)
      const response = await fetch(
        resolveApiUrl(`/ml/progress?playerId=${selectedPlayerId}&windows=30,60,90`, {
          versioned: false,
        })
      )
      if (!response.ok) {
        if (response.status === 404) {
          const errorData = await response.json().catch(() => ({}))
          throw new Error(errorData.detail || 'Dati insufficienti (min 30 giorni)')
        }
        throw new Error('Errore nel caricamento dei progressi')
      }
      const data = await response.json()
      setProgress(data)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Errore nel caricamento dei progressi')
      setProgress(null)
    } finally {
      setLoadingProgress(false)
    }
  }

  const fetchPrediction = async () => {
    try {
      setLoadingPrediction(true)
      const response = await fetch(
        resolveApiUrl(`/ml/predict?playerId=${selectedPlayerId}`, { versioned: false })
      )
      if (!response.ok) {
        if (response.status === 404) {
          const errorData = await response.json().catch(() => ({}))
          throw new Error(errorData.detail || 'Dati insufficienti per la predizione')
        }
        throw new Error('Errore nel caricamento della predizione')
      }
      const data = await response.json()
      setPrediction(data)
    } catch (err) {
      console.error('Error fetching prediction:', err)
      setPrediction(null)
    } finally {
      setLoadingPrediction(false)
    }
  }

  const getTrendIcon = (trend: string) => {
    switch (trend) {
      case 'up':
        return '📈'
      case 'down':
        return '📉'
      default:
        return '➡️'
    }
  }

  const getTrendColor = (trend: string) => {
    switch (trend) {
      case 'up':
        return 'text-green-600'
      case 'down':
        return 'text-red-600'
      default:
        return 'text-gray-600'
    }
  }

  const getInjuryRiskColor = (risk?: number) => {
    if (!risk) return 'text-gray-600'
    if (risk < 0.3) return 'text-green-600'
    if (risk < 0.5) return 'text-yellow-600'
    if (risk < 0.7) return 'text-orange-600'
    return 'text-red-600'
  }

  const getInjuryRiskLabel = (risk?: number) => {
    if (!risk) return 'N/A'
    if (risk < 0.3) return 'Basso'
    if (risk < 0.5) return 'Medio'
    if (risk < 0.7) return 'Alto'
    return 'Molto Alto'
  }

  const selectedPlayer = players.find((p) => p.id === selectedPlayerId)

  return (
    <div className="container mx-auto px-4 py-8 max-w-7xl">
      <div className="mb-8">
        <div className="flex flex-col gap-3 lg:flex-row lg:items-start lg:justify-between">
          <div>
            <h1 className="text-4xl font-bold text-gray-800 mb-2">ML Predittivo</h1>
            <p className="text-gray-600">
              Analisi predittive basate su Machine Learning per progressi tecnico-tattici e rischio infortuni
            </p>
          </div>
          <button
            type="button"
            onClick={() => setShowGuide(true)}
            className="rounded-xl border border-blue-200 bg-gradient-to-r from-blue-50 to-purple-50 px-4 py-2 text-sm font-semibold text-blue-700 hover:from-blue-100 hover:to-purple-100 focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            Apri guida rapida
          </button>
        </div>
      </div>

      {error && (
        <div className="bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded mb-6">
          <div className="flex justify-between items-center">
            <span>{error}</span>
            <button
              onClick={() => setError(null)}
              className="text-red-700 hover:text-red-900"
            >
              ×
            </button>
          </div>
        </div>
      )}

      {/* Model Info Card */}
      {loadingModelCard ? (
        <div className="bg-white rounded-lg shadow p-6 mb-6">
          <div className="animate-pulse">Caricamento Model Info...</div>
        </div>
      ) : modelCard ? (
        <div className="bg-gradient-to-r from-blue-50 to-purple-50 border-l-4 border-blue-500 p-6 mb-6">
          <h3 className="text-lg font-semibold text-gray-800 mb-3">📊 Model Info</h3>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div>
              <p className="text-sm text-gray-600">Framework</p>
              <p className="text-lg font-bold">{modelCard.framework}</p>
            </div>
            <div>
              <p className="text-sm text-gray-600">Versione</p>
              <p className="text-lg font-bold">{modelCard.version}</p>
            </div>
            <div>
              <p className="text-sm text-gray-600">Training Date</p>
              <p className="text-lg font-bold">
                {new Date(modelCard.training_date).toLocaleDateString('it-IT')}
              </p>
            </div>
          </div>
          {Object.keys(modelCard.metrics).length > 0 && (
            <div className="mt-4">
              <p className="text-sm text-gray-600 mb-2">Metriche</p>
              <div className="flex gap-4">
                {Object.entries(modelCard.metrics).map(([key, value]) => (
                  <div key={key}>
                    <span className="text-xs text-gray-500">{key}:</span>{' '}
                    <span className="font-semibold">{value.toFixed(3)}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      ) : (
        <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4 mb-6">
          <p className="text-yellow-800">
            ⚠️ Nessun modello ML caricato. Esegui scripts/train_pytorch.py
          </p>
        </div>
      )}

      {/* Player Selection */}
      <div className="bg-white rounded-lg shadow p-6 mb-6">
        <label className="block text-sm font-medium text-gray-700 mb-2">
          Seleziona Giocatore
        </label>
        <select
          value={selectedPlayerId}
          onChange={(e) => setSelectedPlayerId(e.target.value)}
          className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
          disabled={loading}
        >
          <option value="">-- Select a player --</option>
          {players.map((player) => (
            <option key={player.id} value={player.id}>
              {player.first_name} {player.last_name}
              {player.role_primary ? ` (${player.role_primary})` : ''}
            </option>
          ))}
        </select>
      </div>

      {/* Loading State */}
      {(loadingProgress || loadingPrediction) && (
        <div className="flex justify-center py-12">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
        </div>
      )}

      {/* Progress Scores (30/60/90) */}
      {selectedPlayerId && progress && !loadingProgress && (
        <>
          <div className="bg-white rounded-lg shadow p-6 mb-6">
            <h2 className="text-2xl font-bold text-gray-800 mb-4">
              📈 Progressi Tecnico-Tattici - {selectedPlayer?.first_name}{' '}
              {selectedPlayer?.last_name}
            </h2>

            {/* Progress Cards */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
              {['30', '60', '90'].map((window) => {
                const windowData = progress.windows[window]
                if (!windowData) return null

                return (
                  <div
                    key={window}
                    className="bg-gradient-to-br from-blue-50 to-purple-50 rounded-lg p-6 border-l-4 border-blue-500"
                  >
                    <div className="flex justify-between items-start mb-2">
                      <h3 className="text-lg font-semibold text-gray-800">
                        {window} giorni
                      </h3>
                      <span className={`text-2xl ${getTrendColor(windowData.trend)}`}>
                        {getTrendIcon(windowData.trend)}
                      </span>
                    </div>
                    <p className="text-4xl font-bold text-gray-900 mb-2">
                      {windowData.score.toFixed(1)}
                    </p>
                    <p className={`text-sm font-medium ${getTrendColor(windowData.trend)}`}>
                      Trend: {windowData.trend === 'up' ? 'In aumento' : windowData.trend === 'down' ? 'In calo' : 'Stabile'}
                    </p>
                  </div>
                )
              })}
            </div>

            {/* Sparkline Chart */}
            {progress.windows && Object.keys(progress.windows).length > 0 && (
              <div className="mb-6">
                <h3 className="text-lg font-semibold text-gray-800 mb-3">Trend Progressi</h3>
                <ProgressSparkline
                  data={Object.entries(progress.windows).map(([window, data]) => ({
                    window,
                    score: data.score,
                    trend: data.trend,
                  }))}
                />
              </div>
            )}

            {/* Radar Chart */}
            {progress.explainability && (
              <div className="mb-6">
                <h3 className="text-lg font-semibold text-gray-800 mb-3">
                  Analisi Multidimensionale
                </h3>
                <ProgressRadar data={progress.explainability} />
              </div>
            )}
          </div>

          {/* Injury Risk */}
          {progress.injury_risk !== undefined && (
            <div className="bg-white rounded-lg shadow p-6 mb-6">
              <h2 className="text-2xl font-bold text-gray-800 mb-4">⚠️ Injury Risk</h2>
              <div className="flex items-center gap-4">
                <div className="flex-1">
                  <p className="text-sm text-gray-600 mb-1">Rischio Infortunio</p>
                  <p className={`text-4xl font-bold ${getInjuryRiskColor(progress.injury_risk)}`}>
                    {(progress.injury_risk * 100).toFixed(1)}%
                  </p>
                  <p className={`text-lg font-medium ${getInjuryRiskColor(progress.injury_risk)}`}>
                    {getInjuryRiskLabel(progress.injury_risk)}
                  </p>
                </div>
                <div className="w-32 h-32 rounded-full border-8 flex items-center justify-center"
                  style={{
                    borderColor: progress.injury_risk < 0.3 ? '#10b981' :
                                 progress.injury_risk < 0.5 ? '#f59e0b' :
                                 progress.injury_risk < 0.7 ? '#f97316' : '#ef4444'
                  }}
                >
                  <span className="text-2xl font-bold">
                    {(progress.injury_risk * 100).toFixed(0)}%
                  </span>
                </div>
              </div>
            </div>
          )}

          {/* Explainability */}
          {progress.explainability && (
            <div className="bg-white rounded-lg shadow p-6">
              <h2 className="text-2xl font-bold text-gray-800 mb-4">🔍 Explainability</h2>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                {Object.entries(progress.explainability).map(([key, value]) => (
                  <div key={key} className="bg-gray-50 rounded-lg p-4">
                    <p className="text-sm text-gray-600 mb-1">{key}</p>
                    <p className="text-2xl font-bold text-gray-800">{value.toFixed(2)}</p>
                  </div>
                ))}
              </div>
            </div>
          )}
        </>
      )}

      {/* Empty State */}
      {!selectedPlayerId && !loading && (
        <div className="bg-white rounded-lg shadow p-12 text-center">
          <div className="text-6xl mb-4">🤖</div>
          <h2 className="text-2xl font-bold text-gray-800 mb-2">Select a player</h2>
          <p className="text-gray-600">
            Choose a player from the dropdown to view ML predictive analytics
          </p>
        </div>
      )}

      {/* No Data Message */}
      {selectedPlayerId && !loadingProgress && !progress && (
        <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-8 text-center">
          <p className="text-gray-700">
            Dati insufficienti per questo giocatore.
            <br />
            Assicurati che ci siano almeno 30 giorni di dati disponibili.
          </p>
        </div>
      )}
      <MLPredictiveGuideModal open={showGuide} onClose={() => setShowGuide(false)} />
    </div>
  )
}
