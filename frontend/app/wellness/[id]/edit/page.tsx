'use client'

import { useEffect, useState } from 'react'
import Link from 'next/link'
import { useRouter, useParams } from 'next/navigation'
import { API_URL } from '@/lib/api'
import { PlayerBasic as Player } from '@/types/player'

import { getAccessToken } from '@/lib/auth/session'
export default function EditWellnessPage() {
  const router = useRouter()
  const params = useParams()
  const [players, setPlayers] = useState<Player[]>([])
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [formData, setFormData] = useState({
    date: '',
    player_id: '',
    sleep_hours: '',
    sleep_quality: '',
    hrv_ms: '',
    resting_hr_bpm: '',
    body_weight_kg: '',
    doms_rating: '',
    fatigue_rating: '',
    stress_rating: '',
    mood_rating: '',
    motivation_rating: '',
    hydration_rating: '',
    hydration_pct: '',
    srpe: '',
    session_duration_min: '',
    notes: '',
  })

  useEffect(() => {
    const token = getAccessToken()
    const headers: HeadersInit = {
      'Content-Type': 'application/json',
    }
    if (process.env.NEXT_PUBLIC_SKIP_AUTH !== 'true' && token) {
      headers.Authorization = `Bearer ${token}`
    }

    const load = async () => {
      try {
        setLoading(true)
        setError(null)
        const [entryRes, playersRes] = await Promise.all([
          fetch(`${API_URL}/wellness/${params.id}`, { headers }),
          fetch(`${API_URL}/players`, { headers }),
        ])

        if (!entryRes.ok) {
          throw new Error('Impossibile caricare il record wellness')
        }
        if (!playersRes.ok) {
          throw new Error('Impossibile caricare i giocatori')
        }

        const entry = await entryRes.json()
        const playersData = await playersRes.json()
        setPlayers(playersData)
        setFormData({
          date: entry.date,
          player_id: entry.player_id,
          sleep_hours: entry.sleep_hours?.toString() ?? '',
          sleep_quality: entry.sleep_quality?.toString() ?? '',
          hrv_ms: entry.hrv_ms?.toString() ?? '',
          resting_hr_bpm: entry.resting_hr_bpm?.toString() ?? '',
          body_weight_kg: entry.body_weight_kg?.toString() ?? '',
          doms_rating: entry.doms_rating?.toString() ?? '',
          fatigue_rating: entry.fatigue_rating?.toString() ?? '',
          stress_rating: entry.stress_rating?.toString() ?? '',
          mood_rating: entry.mood_rating?.toString() ?? '',
          motivation_rating: entry.motivation_rating?.toString() ?? '',
          hydration_rating: entry.hydration_rating?.toString() ?? '',
          hydration_pct: entry.hydration_pct?.toString() ?? '',
          srpe: entry.srpe?.toString() ?? '',
          session_duration_min: entry.session_duration_min?.toString() ?? '',
          notes: entry.notes ?? '',
        })
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Errore nel caricamento')
      } finally {
        setLoading(false)
      }
    }

    load()
  }, [params.id])

  const handleChange = (
    event: React.ChangeEvent<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>
  ) => {
    const { name, value } = event.target
    setFormData((current) => ({ ...current, [name]: value }))
  }

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault()

    try {
      setSaving(true)
      setError(null)

      const token = getAccessToken()
      const headers: HeadersInit = {
        'Content-Type': 'application/json',
      }
      if (process.env.NEXT_PUBLIC_SKIP_AUTH !== 'true' && token) {
        headers.Authorization = `Bearer ${token}`
      }

      const srpe = formData.srpe ? parseInt(formData.srpe, 10) : null
      const duration = formData.session_duration_min ? parseInt(formData.session_duration_min, 10) : null
      const trainingLoad = srpe && duration ? srpe * duration : null

      const response = await fetch(`${API_URL}/wellness/${params.id}`, {
        method: 'PATCH',
        headers,
        body: JSON.stringify({
          date: formData.date,
          player_id: formData.player_id,
          sleep_hours: formData.sleep_hours ? parseFloat(formData.sleep_hours) : null,
          sleep_quality: formData.sleep_quality ? parseInt(formData.sleep_quality, 10) : null,
          hrv_ms: formData.hrv_ms ? parseFloat(formData.hrv_ms) : null,
          resting_hr_bpm: formData.resting_hr_bpm ? parseInt(formData.resting_hr_bpm, 10) : null,
          body_weight_kg: formData.body_weight_kg ? parseFloat(formData.body_weight_kg) : null,
          doms_rating: formData.doms_rating ? parseInt(formData.doms_rating, 10) : null,
          fatigue_rating: formData.fatigue_rating ? parseInt(formData.fatigue_rating, 10) : null,
          stress_rating: formData.stress_rating ? parseInt(formData.stress_rating, 10) : null,
          mood_rating: formData.mood_rating ? parseInt(formData.mood_rating, 10) : null,
          motivation_rating: formData.motivation_rating ? parseInt(formData.motivation_rating, 10) : null,
          hydration_rating: formData.hydration_rating ? parseInt(formData.hydration_rating, 10) : null,
          hydration_pct: formData.hydration_pct ? parseFloat(formData.hydration_pct) : null,
          srpe,
          session_duration_min: duration,
          training_load: trainingLoad,
          notes: formData.notes || null,
        }),
      })

      if (!response.ok) {
        const payload = await response.json().catch(() => ({}))
        throw new Error(payload.detail || 'Errore nel salvataggio del wellness')
      }

      router.push(`/wellness/${params.id}`)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Errore nel salvataggio')
    } finally {
      setSaving(false)
    }
  }

  if (loading) {
    return (
      <div className="container mx-auto px-4 py-8">
        <div className="flex justify-center items-center h-64">
          <div className="text-xl text-gray-600">Caricamento...</div>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-[#F8F7F4] px-8 py-8">
      <div className="mx-auto max-w-4xl">
      <div className="mb-6">
        <Link href={`/wellness/${params.id}`} className="text-sm font-medium text-[#27500A] hover:text-[#3B6D11]">
          ← Torna al dettaglio wellness
        </Link>
      </div>

      <h1 className="mb-6 text-3xl font-semibold text-[#1A1917]">Modifica Wellness</h1>

      {error && (
        <div className="mb-6 rounded-xl border border-[#F7C1C1] bg-[#FCEBEB] px-4 py-3 text-[#791F1F]">{error}</div>
      )}

      <form onSubmit={handleSubmit} className="space-y-6 rounded-2xl border border-[#D3D1C7] bg-white p-6 shadow-sm">
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          <div>
            <label className="mb-1 block text-sm font-medium text-[#5F5E5A]">Data</label>
            <input
              type="date"
              name="date"
              value={formData.date}
              onChange={handleChange}
              className="w-full rounded-lg border border-[#D3D1C7] px-3 py-2 focus:border-[#3B6D11] focus:outline-none focus:ring-2 focus:ring-[#EAF3DE]"
            />
          </div>
          <div>
            <label className="mb-1 block text-sm font-medium text-[#5F5E5A]">Giocatore</label>
            <select
              name="player_id"
              value={formData.player_id}
              onChange={handleChange}
              className="w-full rounded-lg border border-[#D3D1C7] px-3 py-2 focus:border-[#3B6D11] focus:outline-none focus:ring-2 focus:ring-[#EAF3DE]"
            >
              <option value="">Seleziona giocatore</option>
              {players.map((player) => (
                <option key={player.id} value={player.id}>
                  {player.first_name} {player.last_name}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
          <input type="number" step="0.1" name="sleep_hours" value={formData.sleep_hours} onChange={handleChange} placeholder="Ore sonno" className="rounded-lg border border-[#D3D1C7] px-3 py-2 focus:border-[#3B6D11] focus:outline-none focus:ring-2 focus:ring-[#EAF3DE]" />
          <input type="number" name="sleep_quality" value={formData.sleep_quality} onChange={handleChange} placeholder="Qualità sonno" className="rounded-lg border border-[#D3D1C7] px-3 py-2 focus:border-[#3B6D11] focus:outline-none focus:ring-2 focus:ring-[#EAF3DE]" />
          <input type="number" step="0.1" name="hrv_ms" value={formData.hrv_ms} onChange={handleChange} placeholder="HRV (ms)" className="rounded-lg border border-[#D3D1C7] px-3 py-2 focus:border-[#3B6D11] focus:outline-none focus:ring-2 focus:ring-[#EAF3DE]" />
          <input type="number" name="resting_hr_bpm" value={formData.resting_hr_bpm} onChange={handleChange} placeholder="FC riposo" className="rounded-lg border border-[#D3D1C7] px-3 py-2 focus:border-[#3B6D11] focus:outline-none focus:ring-2 focus:ring-[#EAF3DE]" />
          <input type="number" step="0.1" name="body_weight_kg" value={formData.body_weight_kg} onChange={handleChange} placeholder="Peso (kg)" className="rounded-lg border border-[#D3D1C7] px-3 py-2 focus:border-[#3B6D11] focus:outline-none focus:ring-2 focus:ring-[#EAF3DE]" />
          <input type="number" name="doms_rating" value={formData.doms_rating} onChange={handleChange} placeholder="DOMS" className="rounded-lg border border-[#D3D1C7] px-3 py-2 focus:border-[#3B6D11] focus:outline-none focus:ring-2 focus:ring-[#EAF3DE]" />
          <input type="number" name="fatigue_rating" value={formData.fatigue_rating} onChange={handleChange} placeholder="Fatica" className="rounded-lg border border-[#D3D1C7] px-3 py-2 focus:border-[#3B6D11] focus:outline-none focus:ring-2 focus:ring-[#EAF3DE]" />
          <input type="number" name="stress_rating" value={formData.stress_rating} onChange={handleChange} placeholder="Stress" className="rounded-lg border border-[#D3D1C7] px-3 py-2 focus:border-[#3B6D11] focus:outline-none focus:ring-2 focus:ring-[#EAF3DE]" />
          <input type="number" name="mood_rating" value={formData.mood_rating} onChange={handleChange} placeholder="Umore" className="rounded-lg border border-[#D3D1C7] px-3 py-2 focus:border-[#3B6D11] focus:outline-none focus:ring-2 focus:ring-[#EAF3DE]" />
          <input type="number" name="motivation_rating" value={formData.motivation_rating} onChange={handleChange} placeholder="Motivazione" className="rounded-lg border border-[#D3D1C7] px-3 py-2 focus:border-[#3B6D11] focus:outline-none focus:ring-2 focus:ring-[#EAF3DE]" />
          <input type="number" name="hydration_rating" value={formData.hydration_rating} onChange={handleChange} placeholder="Idratazione" className="rounded-lg border border-[#D3D1C7] px-3 py-2 focus:border-[#3B6D11] focus:outline-none focus:ring-2 focus:ring-[#EAF3DE]" />
          <input type="number" step="0.1" name="hydration_pct" value={formData.hydration_pct} onChange={handleChange} placeholder="Idratazione %" className="rounded-lg border border-[#D3D1C7] px-3 py-2 focus:border-[#3B6D11] focus:outline-none focus:ring-2 focus:ring-[#EAF3DE]" />
          <input type="number" name="srpe" value={formData.srpe} onChange={handleChange} placeholder="sRPE" className="rounded-lg border border-[#D3D1C7] px-3 py-2 focus:border-[#3B6D11] focus:outline-none focus:ring-2 focus:ring-[#EAF3DE]" />
          <input type="number" name="session_duration_min" value={formData.session_duration_min} onChange={handleChange} placeholder="Durata sessione" className="rounded-lg border border-[#D3D1C7] px-3 py-2 focus:border-[#3B6D11] focus:outline-none focus:ring-2 focus:ring-[#EAF3DE]" />
        </div>

        <div>
          <textarea
            name="notes"
            value={formData.notes}
            onChange={handleChange}
            rows={4}
            placeholder="Note"
            className="w-full rounded-lg border border-[#D3D1C7] px-3 py-2 focus:border-[#3B6D11] focus:outline-none focus:ring-2 focus:ring-[#EAF3DE]"
          />
        </div>

        <div className="flex justify-end gap-3">
          <Link href={`/wellness/${params.id}`} className="rounded-lg bg-[#F1EFE8] px-4 py-2 text-[#5F5E5A] hover:bg-[#EAF3DE] hover:text-[#27500A]">
            Annulla
          </Link>
          <button
            type="submit"
            disabled={saving}
            className="rounded-lg bg-[#3B6D11] px-4 py-2 text-[#EAF3DE] disabled:bg-[#A7BF8A]"
          >
            {saving ? 'Salvataggio...' : 'Salva modifiche'}
          </button>
        </div>
      </form>
      </div>
    </div>
  )
}
