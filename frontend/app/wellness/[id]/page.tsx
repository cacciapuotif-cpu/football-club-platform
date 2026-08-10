'use client'

import { useEffect, useState } from 'react'
import { useRouter } from 'next/navigation'
import Link from 'next/link'
import { PlayerBasic as Player } from '@/types/player'
import { API_URL } from '@/lib/api'
import { BaselineMetricGroup } from '@/components/baseline/BaselineMetricGroup'
import type { MetricVsBaseline } from '@/types/baseline'

import { getAccessToken } from '@/lib/auth/session'
interface WellnessData {
  id: string
  date: string
  player_id: string
  sleep_hours: number | null
  sleep_quality: number | null
  sleep_start_hhmm: string | null
  wake_time_hhmm: string | null
  hrv_ms: number | null
  resting_hr_bpm: number | null
  body_weight_kg: number | null
  doms_rating: number | null
  fatigue_rating: number | null
  stress_rating: number | null
  mood_rating: number | null
  motivation_rating: number | null
  hydration_rating: number | null
  hydration_pct: number | null
  srpe: number | null
  session_duration_min: number | null
  training_load: number | null
  notes: string | null
  athlete_id: string | null
  metrics: MetricVsBaseline[]
}

export default function WellnessDetailPage({ params }: { params: { id: string } }) {
  const router = useRouter()
  const [wellness, setWellness] = useState<WellnessData | null>(null)
  const [player, setPlayer] = useState<Player | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    // Skip authentication in development mode
    if (process.env.NEXT_PUBLIC_SKIP_AUTH === 'true') {
      fetchWellness()
      return
    }

    const token = getAccessToken()
    if (!token) {
      router.push('/login')
      return
    }
    fetchWellness()
  }, [params.id, router])

  const fetchWellness = async () => {
    try {
      setLoading(true)
      const token = getAccessToken()

      const headers: HeadersInit = {
        'Content-Type': 'application/json',
      }

      // Add auth header only if not in skip mode
      if (process.env.NEXT_PUBLIC_SKIP_AUTH !== 'true' && token) {
        headers['Authorization'] = `Bearer ${token}`
      }

      const response = await fetch(`${API_URL}/wellness/${params.id}`, {
        headers,
      })

      if (!response.ok) {
        throw new Error('Errore nel caricamento dei dati wellness')
      }

      const data = await response.json()
      setWellness(data)

      // Fetch player info
      if (data.player_id) {
        const playerHeaders: HeadersInit = {
          'Content-Type': 'application/json',
        }

        // Add auth header only if not in skip mode
        if (process.env.NEXT_PUBLIC_SKIP_AUTH !== 'true' && token) {
          playerHeaders['Authorization'] = `Bearer ${token}`
        }

        const playerRes = await fetch(`${API_URL}/players/${data.player_id}`, {
          headers: playerHeaders,
        })

        if (playerRes.ok) {
          const playerData = await playerRes.json()
          setPlayer(playerData)
        }
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Errore sconosciuto')
    } finally {
      setLoading(false)
    }
  }

  const formatDate = (dateString: string) => {
    const date = new Date(dateString)
    return new Intl.DateTimeFormat('it-IT', {
      day: '2-digit',
      month: '2-digit',
      year: 'numeric',
    }).format(date)
  }

  const getRatingColor = (rating: number | null) => {
    if (!rating) return 'bg-[#D3D1C7]'
    if (rating >= 4) return 'bg-[#3B6D11]'
    if (rating >= 3) return 'bg-[#EF9F27]'
    return 'bg-[#E24B4A]'
  }

  const getRatingLabel = (rating: number | null) => {
    if (!rating) return '-'
    if (rating === 1) return 'Molto Basso'
    if (rating === 2) return 'Basso'
    if (rating === 3) return 'Normale'
    if (rating === 4) return 'Alto'
    if (rating === 5) return 'Molto Alto'
    return rating.toString()
  }

  if (loading) {
    return (
      <div className="mx-auto max-w-5xl px-8 py-8">
        <div className="flex justify-center items-center h-64">
          <div className="text-xl text-[#5F5E5A]">Caricamento...</div>
        </div>
      </div>
    )
  }

  if (error || !wellness) {
    return (
      <div className="mx-auto max-w-5xl px-8 py-8">
        <div className="mb-6 rounded-xl border border-[#F7C1C1] bg-[#FCEBEB] px-4 py-3 text-[#791F1F]">
          {error || 'Dati wellness non trovati'}
        </div>
        <Link href="/wellness" className="text-sm font-medium text-[#27500A] hover:text-[#3B6D11]">
          ← Torna alla lista wellness
        </Link>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-[#F8F7F4] px-8 py-8">
      <div className="mx-auto max-w-5xl">
      <div className="mb-6">
        <Link href="/wellness" className="text-sm font-medium text-[#27500A] hover:text-[#3B6D11]">
          ← Torna alla lista wellness
        </Link>
      </div>

      <div className="rounded-2xl border border-[#D3D1C7] bg-white p-8 shadow-sm">
        {/* Header */}
        <div className="mb-8 flex items-start justify-between border-b border-[#D3D1C7] pb-6">
          <div>
            <h1 className="mb-2 text-3xl font-semibold text-[#1A1917]">
              Monitoraggio Wellness
            </h1>
            <p className="text-lg text-[#5F5E5A]">
              {formatDate(wellness.date)}
              {player && (
                <span className="ml-2">
                  • {player.first_name} {player.last_name}
                </span>
              )}
            </p>
          </div>
          <Link
            href={`/wellness/${params.id}/edit`}
            className="rounded-lg bg-[#3B6D11] px-4 py-2 text-sm font-medium text-[#EAF3DE] hover:bg-[#27500A]"
          >
            Modifica
          </Link>
        </div>

        <section className="mb-8 rounded-xl border border-[#D3D1C7] bg-[#F8F7F4] p-5">
          <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-[#5F5E5A]">
            Rispetto al suo normale
          </h2>
          <BaselineMetricGroup family="wellness" metrics={wellness.metrics} />
        </section>

        {/* Sleep Section */}
        <div className="mb-8">
          <h2 className="mb-4 border-b border-[#D3D1C7] pb-2 text-xl font-semibold text-[#1A1917]">
            😴 Sonno
          </h2>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            {wellness.sleep_hours !== null && (
              <div className="rounded-xl border border-[#D3D1C7] bg-[#F1EFE8] p-4">
                <p className="mb-1 text-sm text-[#888780]">Ore di Sonno</p>
                <p className="font-mono text-3xl font-bold text-[#3B6D11]">{wellness.sleep_hours}h</p>
              </div>
            )}

            {wellness.sleep_quality !== null && (
              <div className="rounded-xl border border-[#D3D1C7] bg-[#F1EFE8] p-4">
                <p className="mb-1 text-sm text-[#888780]">Qualità</p>
                <div className="flex items-center gap-2">
                  <p className="font-mono text-2xl font-bold text-[#3B6D11]">{wellness.sleep_quality}/5</p>
                  <div className="flex gap-1">
                    {[1, 2, 3, 4, 5].map((i) => (
                      <div
                        key={i}
                        className={`w-2 h-6 rounded ${
                          i <= wellness.sleep_quality! ? getRatingColor(wellness.sleep_quality) : 'bg-[#D3D1C7]'
                        }`}
                      />
                    ))}
                  </div>
                </div>
              </div>
            )}

            {wellness.sleep_start_hhmm && (
              <div className="rounded-xl border border-[#D3D1C7] bg-[#F1EFE8] p-4">
                <p className="mb-1 text-sm text-[#888780]">Ora Inizio</p>
                <p className="font-mono text-2xl font-bold text-[#3B6D11]">{wellness.sleep_start_hhmm}</p>
              </div>
            )}

            {wellness.wake_time_hhmm && (
              <div className="rounded-xl border border-[#D3D1C7] bg-[#F1EFE8] p-4">
                <p className="mb-1 text-sm text-[#888780]">Ora Risveglio</p>
                <p className="font-mono text-2xl font-bold text-[#3B6D11]">{wellness.wake_time_hhmm}</p>
              </div>
            )}
          </div>
        </div>

        {/* Recovery Section */}
        <div className="mb-8">
          <h2 className="mb-4 border-b border-[#D3D1C7] pb-2 text-xl font-semibold text-[#1A1917]">
            💪 Recupero
          </h2>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            {wellness.hrv_ms !== null && (
              <div className="rounded-xl border border-[#D3D1C7] bg-[#EAF3DE] p-4">
                <p className="mb-1 text-sm text-[#888780]">HRV</p>
                <p className="font-mono text-3xl font-bold text-[#27500A]">{wellness.hrv_ms?.toFixed(0) || '0'} ms</p>
              </div>
            )}

            {wellness.resting_hr_bpm !== null && (
              <div className="rounded-xl border border-[#F7C1C1] bg-[#FCEBEB] p-4">
                <p className="mb-1 text-sm text-[#888780]">FC Riposo</p>
                <p className="font-mono text-3xl font-bold text-[#791F1F]">{wellness.resting_hr_bpm} bpm</p>
              </div>
            )}

            {wellness.body_weight_kg !== null && (
              <div className="rounded-xl border border-[#C8DDF4] bg-[#E6F1FB] p-4">
                <p className="mb-1 text-sm text-[#888780]">Peso</p>
                <p className="font-mono text-3xl font-bold text-[#0C447C]">{wellness.body_weight_kg?.toFixed(1) || '0'} kg</p>
              </div>
            )}

            {wellness.doms_rating !== null && (
              <div className="rounded-xl border border-[#F0D7A5] bg-[#FAEEDA] p-4">
                <p className="mb-1 text-sm text-[#888780]">DOMS</p>
                <p className="font-mono text-2xl font-bold text-[#633806]">{wellness.doms_rating}/5</p>
                <p className="mt-1 text-xs text-[#5F5E5A]">{getRatingLabel(wellness.doms_rating)}</p>
              </div>
            )}
          </div>
        </div>

        {/* Subjective Ratings */}
        <div className="mb-8">
          <h2 className="mb-4 border-b border-[#D3D1C7] pb-2 text-xl font-semibold text-[#1A1917]">
            🧠 Stato Percepito
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {wellness.fatigue_rating !== null && (
              <div className="flex items-center justify-between rounded-xl border border-[#D3D1C7] bg-[#F8F7F4] p-4">
                <div>
                  <p className="text-sm text-[#888780]">Fatica</p>
                  <p className="font-mono text-lg font-bold text-[#1A1917]">{wellness.fatigue_rating}/5</p>
                  <p className="text-sm text-[#5F5E5A]">{getRatingLabel(wellness.fatigue_rating)}</p>
                </div>
                <div className="flex gap-1">
                  {[1, 2, 3, 4, 5].map((i) => (
                    <div
                      key={i}
                      className={`w-3 h-8 rounded ${
                        i <= wellness.fatigue_rating! ? getRatingColor(wellness.fatigue_rating) : 'bg-[#D3D1C7]'
                      }`}
                    />
                  ))}
                </div>
              </div>
            )}

            {wellness.stress_rating !== null && (
              <div className="flex items-center justify-between rounded-xl border border-[#D3D1C7] bg-[#F8F7F4] p-4">
                <div>
                  <p className="text-sm text-[#888780]">Stress</p>
                  <p className="font-mono text-lg font-bold text-[#1A1917]">{wellness.stress_rating}/5</p>
                  <p className="text-sm text-[#5F5E5A]">{getRatingLabel(wellness.stress_rating)}</p>
                </div>
                <div className="flex gap-1">
                  {[1, 2, 3, 4, 5].map((i) => (
                    <div
                      key={i}
                      className={`w-3 h-8 rounded ${
                        i <= wellness.stress_rating! ? getRatingColor(wellness.stress_rating) : 'bg-[#D3D1C7]'
                      }`}
                    />
                  ))}
                </div>
              </div>
            )}

            {wellness.mood_rating !== null && (
              <div className="flex items-center justify-between rounded-xl border border-[#D3D1C7] bg-[#F8F7F4] p-4">
                <div>
                  <p className="text-sm text-[#888780]">Umore</p>
                  <p className="font-mono text-lg font-bold text-[#1A1917]">{wellness.mood_rating}/5</p>
                  <p className="text-sm text-[#5F5E5A]">{getRatingLabel(wellness.mood_rating)}</p>
                </div>
                <div className="flex gap-1">
                  {[1, 2, 3, 4, 5].map((i) => (
                    <div
                      key={i}
                      className={`w-3 h-8 rounded ${
                        i <= wellness.mood_rating! ? getRatingColor(wellness.mood_rating) : 'bg-[#D3D1C7]'
                      }`}
                    />
                  ))}
                </div>
              </div>
            )}

            {wellness.motivation_rating !== null && (
              <div className="flex items-center justify-between rounded-xl border border-[#D3D1C7] bg-[#F8F7F4] p-4">
                <div>
                  <p className="text-sm text-[#888780]">Motivazione</p>
                  <p className="font-mono text-lg font-bold text-[#1A1917]">{wellness.motivation_rating}/5</p>
                  <p className="text-sm text-[#5F5E5A]">{getRatingLabel(wellness.motivation_rating)}</p>
                </div>
                <div className="flex gap-1">
                  {[1, 2, 3, 4, 5].map((i) => (
                    <div
                      key={i}
                      className={`w-3 h-8 rounded ${
                        i <= wellness.motivation_rating! ? getRatingColor(wellness.motivation_rating) : 'bg-[#D3D1C7]'
                      }`}
                    />
                  ))}
                </div>
              </div>
            )}

            {wellness.hydration_rating !== null && (
              <div className="flex items-center justify-between rounded-xl border border-[#D3D1C7] bg-[#F8F7F4] p-4">
                <div>
                  <p className="text-sm text-[#888780]">Idratazione</p>
                  <p className="font-mono text-lg font-bold text-[#1A1917]">{wellness.hydration_rating}/5</p>
                  {wellness.hydration_pct && (
                    <p className="text-sm text-[#5F5E5A]">{wellness.hydration_pct?.toFixed(0) || '0'}%</p>
                  )}
                </div>
                <div className="flex gap-1">
                  {[1, 2, 3, 4, 5].map((i) => (
                    <div
                      key={i}
                      className={`w-3 h-8 rounded ${
                        i <= wellness.hydration_rating! ? 'bg-[#185FA5]' : 'bg-[#D3D1C7]'
                      }`}
                    />
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Training Load */}
        {(wellness.srpe !== null || wellness.session_duration_min !== null || wellness.training_load !== null) && (
          <div className="mb-8">
            <h2 className="mb-4 border-b border-[#D3D1C7] pb-2 text-xl font-semibold text-[#1A1917]">
              🏃 Carico di Allenamento (sRPE)
            </h2>
            <div className="grid grid-cols-3 gap-4">
              {wellness.srpe !== null && (
                <div className="rounded-xl border border-[#F0D7A5] bg-[#FAEEDA] p-4">
                  <p className="mb-1 text-sm text-[#888780]">RPE</p>
                  <p className="font-mono text-3xl font-bold text-[#854F0B]">{wellness.srpe}/10</p>
                </div>
              )}

              {wellness.session_duration_min !== null && (
                <div className="rounded-xl border border-[#F0D7A5] bg-[#FAEEDA] p-4">
                  <p className="mb-1 text-sm text-[#888780]">Durata</p>
                  <p className="font-mono text-3xl font-bold text-[#854F0B]">{wellness.session_duration_min} min</p>
                </div>
              )}

              {wellness.training_load !== null && (
                <div className="rounded-xl border border-[#F0D7A5] bg-[#FAEEDA] p-4">
                  <p className="mb-1 text-sm text-[#888780]">Carico Totale</p>
                  <p className="font-mono text-3xl font-bold text-[#854F0B]">{wellness.training_load?.toFixed(0) || '0'} AU</p>
                </div>
              )}
            </div>
          </div>
        )}

        {/* Notes */}
        {wellness.notes && (
          <div className="mb-8">
            <h2 className="mb-4 border-b border-[#D3D1C7] pb-2 text-xl font-semibold text-[#1A1917]">📝 Note</h2>
            <p className="whitespace-pre-line rounded-xl border border-[#D3D1C7] bg-[#F8F7F4] p-4 text-[#5F5E5A]">{wellness.notes}</p>
          </div>
        )}

        {/* Actions */}
        <div className="flex gap-4 border-t border-[#D3D1C7] pt-6">
          {player && (
            <Link
              href={`/players/${player.id}/dashboard`}
              className="rounded-lg bg-[#3B6D11] px-6 py-2 text-[#EAF3DE] transition-colors hover:bg-[#27500A]"
            >
              Dashboard Giocatore
            </Link>
          )}
          <button
            onClick={() => window.print()}
            className="rounded-lg bg-[#F1EFE8] px-6 py-2 text-[#5F5E5A] transition-colors hover:bg-[#EAF3DE] hover:text-[#27500A]"
          >
            Stampa
          </button>
        </div>
      </div>
      </div>
    </div>
  )
}
