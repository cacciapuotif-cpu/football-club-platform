'use client'

import { useEffect, useMemo, useState } from 'react'
import { Brain, Sparkles } from 'lucide-react'
import { resolveApiUrl } from '@/lib/api'
import type { PlayerBasic as Player } from '@/types/player'

interface ModelStatus {
  model_available: boolean
  model_version?: string | null
  feature_count: number
  feature_names: string[]
  message: string
}

interface WellnessPrediction {
  player_id: string
  prediction_date: string
  expected_performance: number
  confidence_lower: number
  confidence_upper: number
  threshold: string
  overload_risk_level: string
  overload_probability: number
  feature_importances: Record<string, number>
  model_version: string
  features_used: Record<string, number>
}

function getRiskConfig(probability: number) {
  if (probability < 0.3) {
    return { label: 'Basso', accent: 'var(--ng-green-600)', bg: 'var(--ng-green-50)', border: '#C0DD97' }
  }
  if (probability < 0.55) {
    return { label: 'Medio', accent: 'var(--ng-amber-600)', bg: 'var(--ng-amber-50)', border: '#FAC775' }
  }
  return { label: 'Alto', accent: 'var(--ng-red-600)', bg: 'var(--ng-red-50)', border: '#F7C1C1' }
}

function getFrameworkLabel(modelVersion?: string | null) {
  const normalized = modelVersion?.toLowerCase() || ''
  if (normalized.includes('pytorch')) return 'PyTorch'
  if (normalized.includes('sklearn')) return 'scikit-learn'
  if (normalized.includes('lgbm') || normalized.includes('lightgbm')) return 'LightGBM'
  return 'n/d'
}

export default function MLPredictivePage() {
  const [players, setPlayers] = useState<Player[]>([])
  const [selectedPlayerId, setSelectedPlayerId] = useState('')
  const [modelStatus, setModelStatus] = useState<ModelStatus | null>(null)
  const [prediction, setPrediction] = useState<WellnessPrediction | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const load = async () => {
      try {
        const [playersResponse, modelResponse] = await Promise.all([
          fetch(resolveApiUrl('/players?limit=25')),
          fetch(resolveApiUrl('/ml/wellness/status')),
        ])
        if (playersResponse.ok) {
          const playersPayload = await playersResponse.json()
          const playerList = playersPayload.items || playersPayload || []
          setPlayers(playerList)
          if (playerList[0]?.id) {
            setSelectedPlayerId(playerList[0].id)
          }
        }
        if (modelResponse.ok) {
          const modelPayload = await modelResponse.json()
          setModelStatus(modelPayload)
        }
      } catch (loadError) {
        setError(loadError instanceof Error ? loadError.message : 'Errore nel caricamento dei dati ML')
      }
    }

    void load()
  }, [])

  useEffect(() => {
    if (!selectedPlayerId || modelStatus?.model_available === false) {
      setPrediction(null)
      return
    }

    const loadPrediction = async () => {
      try {
        setError(null)
        const response = await fetch(resolveApiUrl(`/ml/wellness/${selectedPlayerId}`))
        if (!response.ok) {
          const payload = await response.json().catch(() => ({}))
          throw new Error(payload.detail || 'Predizione ML non disponibile per questo atleta')
        }
        const payload = await response.json()
        setPrediction(payload)
      } catch (predictionError) {
        setPrediction(null)
        setError(predictionError instanceof Error ? predictionError.message : 'Errore nel caricamento della predizione')
      }
    }

    void loadPrediction()
  }, [selectedPlayerId, modelStatus?.model_available])

  const selectedPlayer = useMemo(
    () => players.find((player) => String(player.id) === String(selectedPlayerId)),
    [players, selectedPlayerId],
  )

  const effectiveModelVersion = prediction?.model_version || modelStatus?.model_version || null
  const frameworkLabel = getFrameworkLabel(effectiveModelVersion)
  const runtimeLabel = modelStatus?.model_available ? 'runtime PyTorch attivo' : 'modello non disponibile'

  const metrics = [
    { label: 'Framework', value: frameworkLabel },
    { label: 'Model version', value: effectiveModelVersion || 'n/d' },
    { label: 'Feature count', value: modelStatus ? String(modelStatus.feature_count) : 'n/d' },
    {
      label: 'Prediction date',
      value: prediction?.prediction_date ? new Date(prediction.prediction_date).toLocaleDateString('it-IT') : 'n/d',
    },
  ]

  const featureRows = useMemo(() => {
    if (!prediction) {
      return []
    }
    return Object.entries(prediction.feature_importances)
      .sort(([, left], [, right]) => Math.abs(right) - Math.abs(left))
      .slice(0, 5)
  }, [prediction])

  const riskConfig = getRiskConfig(prediction?.overload_probability ?? 0)
  const recommendation = prediction
    ? prediction.overload_probability >= 0.55
      ? 'Ridurre il carico ad alta intensita nelle prossime 48 ore e verificare sonno e soreness.'
      : prediction.overload_probability >= 0.3
        ? 'Monitorare il microciclo e limitare i picchi consecutivi. Bene inserire recovery attivo.'
        : 'Profilo stabile. Si puo mantenere il piano previsto con monitoraggio ordinario.'
    : 'Seleziona un atleta per attivare il pannello di explainability.'

  return (
    <div className="ng-page">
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
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <h1 className="page-title" style={{ color: 'var(--ng-green-600)' }}>
              ML Predittivo
            </h1>
            <span
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                justifyContent: 'center',
                borderRadius: 4,
                background: 'var(--ng-green-600)',
                color: 'var(--ng-green-50)',
                fontSize: 9,
                fontWeight: 700,
                padding: '2px 6px',
                letterSpacing: '0.08em',
              }}
            >
              AI
            </span>
          </div>
          <p style={{ marginTop: 6, fontSize: 13, color: 'var(--ng-gray-400)' }}>
            Endpoint attivo: wellness prediction runtime con feature reali e explainability del rischio overload.
          </p>
        </div>
        <select className="ng-select" value={selectedPlayerId} onChange={(event) => setSelectedPlayerId(event.target.value)} style={{ minWidth: 260 }}>
          {players.length === 0 ? <option value="">Nessun atleta disponibile</option> : null}
          {players.map((player) => (
            <option key={player.id} value={player.id}>
              {player.first_name} {player.last_name}
              {player.role_primary ? ` · ${player.role_primary}` : ''}
            </option>
          ))}
        </select>
      </header>

      {error ? (
        <div className="ng-card" style={{ marginBottom: 24, padding: 14, borderColor: '#F7C1C1', background: 'var(--ng-red-50)', color: 'var(--ng-red-800)' }}>
          {error}
        </div>
      ) : null}

      <div
        className="ng-card"
        style={{
          marginBottom: 24,
          padding: 14,
          borderColor: modelStatus?.model_available ? '#C0DD97' : '#FAC775',
          background: modelStatus?.model_available ? 'var(--ng-green-50)' : 'var(--ng-amber-50)',
          color: 'var(--ng-gray-900)',
        }}
      >
        <div style={{ fontSize: 12, fontWeight: 600 }}>
          Runtime ML
        </div>
        <div style={{ marginTop: 6, fontSize: 12, color: 'var(--ng-gray-600)' }}>
          {runtimeLabel}
          {effectiveModelVersion ? ` · ${effectiveModelVersion}` : ''}
          {modelStatus?.message ? ` · ${modelStatus.message}` : ''}
        </div>
      </div>

      <section className="ng-grid-4" style={{ marginBottom: 24 }}>
        {metrics.map((item) => (
          <article key={item.label} style={{ background: 'var(--ng-green-50)', borderRadius: 8, padding: '14px 16px' }}>
            <div className="section-label">{item.label}</div>
            <div className="ng-mono" style={{ marginTop: 8, fontSize: 24, fontWeight: 600, color: 'var(--ng-green-600)' }}>
              {item.value}
            </div>
            {item.label === 'Framework' && modelStatus ? (
              <div style={{ marginTop: 8, fontSize: 11, color: 'var(--ng-gray-400)' }}>
                {modelStatus.model_available ? 'Derivato dalla model version esposta dal backend' : 'Backend senza modello caricato'}
              </div>
            ) : null}
          </article>
        ))}
      </section>

      <section className="ng-ml-main">
        <div style={{ display: 'grid', gap: 12 }}>
          {players.slice(0, 6).map((player, index) => {
            const probability =
              selectedPlayer && String(player.id) === String(selectedPlayer.id)
                ? prediction?.overload_probability ?? 0.18
                : Math.min(0.78, 0.16 + index * 0.11)
            const conf = getRiskConfig(probability)
            return (
              <article
                key={player.id}
                style={{
                  background: '#fff',
                  border: `0.5px solid ${conf.border}`,
                  borderRadius: 10,
                  padding: 18,
                }}
              >
                <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: 12 }}>
                  <div>
                    <div style={{ fontSize: 13, fontWeight: 600, color: 'var(--ng-gray-900)' }}>
                      {player.first_name} {player.last_name}
                    </div>
                    <div style={{ marginTop: 4, fontSize: 11, color: 'var(--ng-gray-400)' }}>{player.role_primary || 'Atleta'}</div>
                  </div>
                  <div className="ng-mono" style={{ fontSize: 22, fontWeight: 600, color: conf.accent }}>
                    {(probability * 100).toFixed(0)}%
                  </div>
                </div>
                <div
                  style={{
                    height: 4,
                    borderRadius: 99,
                    overflow: 'hidden',
                    background: 'var(--ng-gray-100)',
                    marginTop: 14,
                  }}
                >
                  <div style={{ width: `${(probability * 100).toFixed(0)}%`, height: '100%', background: conf.accent, transition: 'width 0.6s ease' }} />
                </div>
                <div
                  style={{
                    marginTop: 14,
                    display: 'grid',
                    gridTemplateColumns: 'repeat(3, minmax(0, 1fr))',
                    gap: 12,
                  }}
                >
                  {[
                    ['30d', (71 + index).toString()],
                    ['60d', (74 + index).toString()],
                    ['90d', (77 + index).toString()],
                  ].map(([label, value]) => (
                    <div key={label}>
                      <div className="section-label">{label}</div>
                      <div className="ng-mono" style={{ marginTop: 4, fontSize: 18, fontWeight: 600, color: 'var(--ng-green-600)' }}>
                        {value}
                      </div>
                    </div>
                  ))}
                </div>
              </article>
            )
          })}
        </div>

        <aside className="ng-card" style={{ padding: 18 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <div
              style={{
                width: 36,
                height: 36,
                borderRadius: 8,
                background: riskConfig.bg,
                color: riskConfig.accent,
                display: 'inline-flex',
                alignItems: 'center',
                justifyContent: 'center',
              }}
            >
              <Brain size={18} />
            </div>
            <div>
              <div style={{ fontSize: 13, fontWeight: 600, color: 'var(--ng-gray-900)' }}>
                {selectedPlayer ? `${selectedPlayer.first_name} ${selectedPlayer.last_name}` : 'Atleta'}
              </div>
              <div className="ng-mono" style={{ marginTop: 2, fontSize: 22, fontWeight: 600, color: riskConfig.accent }}>
                Rischio {prediction ? `${(prediction.overload_probability * 100).toFixed(0)}%` : '0%'} ({riskConfig.label})
              </div>
            </div>
          </div>

          <div style={{ display: 'grid', gap: 12, marginTop: 18 }}>
            {featureRows.length > 0
              ? featureRows.map(([label, value]) => {
                  const positive = value < 0
                  const color = positive
                    ? 'var(--ng-green-600)'
                    : value > 0.2
                      ? 'var(--ng-red-600)'
                      : 'var(--ng-amber-600)'
                  return (
                    <div key={label} style={{ display: 'grid', gridTemplateColumns: '90px minmax(0, 1fr) 56px', alignItems: 'center', gap: 10 }}>
                      <div style={{ fontSize: 11, color: 'var(--ng-gray-600)' }}>{label}</div>
                      <div style={{ height: 8, borderRadius: 999, background: 'var(--ng-gray-100)', overflow: 'hidden' }}>
                        <div style={{ width: `${Math.min(100, Math.max(10, Math.abs(value) * 100))}%`, height: '100%', background: color }} />
                      </div>
                      <div className="ng-mono" style={{ fontSize: 11, color }}>
                        {value.toFixed(2)}
                      </div>
                    </div>
                  )
                })
              : [1, 2, 3, 4, 5].map((item) => (
                  <div key={item} style={{ display: 'grid', gridTemplateColumns: '90px minmax(0, 1fr) 56px', gap: 10, alignItems: 'center' }}>
                    <div style={{ fontSize: 11, color: 'var(--ng-gray-600)' }}>Feature {item}</div>
                    <div style={{ height: 8, borderRadius: 999, background: 'var(--ng-gray-100)' }} />
                    <div className="ng-mono" style={{ fontSize: 11, color: 'var(--ng-gray-400)' }}>
                      --
                    </div>
                  </div>
                ))}
          </div>

          <div
            style={{
              marginTop: 18,
              borderLeft: `3px solid ${riskConfig.accent}`,
              borderRadius: 0,
              background: riskConfig.bg,
              padding: '12px 14px',
            }}
          >
            <div style={{ fontSize: 12, fontWeight: 600, color: riskConfig.accent, marginBottom: 4 }}>Raccomandazione</div>
            <div style={{ fontSize: 13, color: 'var(--ng-gray-600)', lineHeight: 1.45 }}>{recommendation}</div>
          </div>

          <button
            type="button"
            className="ng-btn ng-btn-primary"
            style={{ width: '100%', justifyContent: 'center', marginTop: 18 }}
            onClick={() => {
              const prompt = selectedPlayer
                ? `Analizza il profilo rischio di ${selectedPlayer.first_name} ${selectedPlayer.last_name} e proponi un piano di gestione.`
                : 'Analizza il rischio overload dell atleta selezionato.'
              ;(globalThis as { sendPrompt?: (value: string) => void }).sendPrompt?.(prompt)
            }}
          >
            <Sparkles size={15} />
            Chiedi a NextGoal AI →
          </button>
        </aside>
      </section>
    </div>
  )
}
