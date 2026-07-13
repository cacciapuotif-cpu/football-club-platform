'use client'

import { useEffect, useMemo, useState } from 'react'
import Link from 'next/link'
import { useRouter } from 'next/navigation'
import { API_URL } from '@/lib/api'
import type { SessionDetail, TeamOption } from '@/types/sessions'

import { getAccessToken } from '@/lib/auth/session'
type Props = {
  params: { id: string }
}

type FormState = {
  team_id: string
  type: 'training' | 'match' | 'recovery' | 'other'
  start_date: string
  start_time: string
  end_date: string
  end_time: string
  rpe_avg: string
  load: string
  notes: string
}

const toLocalDate = (value: string) => new Date(value).toISOString().slice(0, 10)
const toLocalTime = (value: string) => new Date(value).toISOString().slice(11, 16)

export default function SessionEditPage({ params }: Props) {
  const router = useRouter()
  const [teams, setTeams] = useState<TeamOption[]>([])
  const [form, setForm] = useState<FormState | null>(null)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)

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

        const [sessionRes, teamsRes] = await Promise.all([
          fetch(`${API_URL}/sessions/${params.id}`, { headers }),
          fetch(`${API_URL}/teams`, { headers }),
        ])

        if (!sessionRes.ok) {
          throw new Error('Impossibile caricare la sessione')
        }
        if (!teamsRes.ok) {
          throw new Error('Impossibile caricare i team')
        }

        const sessionData: SessionDetail = await sessionRes.json()
        const teamsData = await teamsRes.json()
        const session = sessionData.session
        const endValue = session.end_ts ?? session.start_ts

        setTeams((teamsData?.teams || teamsData?.items || []).map((team: TeamOption) => ({
          id: team.id,
          name: team.name,
        })))
        setForm({
          team_id: session.team_id,
          type: session.type,
          start_date: toLocalDate(session.start_ts),
          start_time: toLocalTime(session.start_ts),
          end_date: toLocalDate(endValue),
          end_time: toLocalTime(endValue),
          rpe_avg: session.rpe_avg?.toString() ?? '',
          load: session.load?.toString() ?? '',
          notes: session.notes ?? '',
        })
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Errore nel caricamento')
      } finally {
        setLoading(false)
      }
    }

    load()
  }, [params.id])

  const isValid = useMemo(() => {
    return Boolean(form?.team_id && form.start_date && form.start_time && form.end_date && form.end_time)
  }, [form])

  const handleChange = (
    event: React.ChangeEvent<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>
  ) => {
    const { name, value } = event.target
    setForm((current) => (current ? { ...current, [name]: value } : current))
  }

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault()
    if (!form) return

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

      const response = await fetch(`${API_URL}/sessions/${params.id}`, {
        method: 'PATCH',
        headers,
        body: JSON.stringify({
          team_id: form.team_id,
          type: form.type,
          start_ts: new Date(`${form.start_date}T${form.start_time}`).toISOString(),
          end_ts: new Date(`${form.end_date}T${form.end_time}`).toISOString(),
          rpe_avg: form.rpe_avg ? parseFloat(form.rpe_avg) : null,
          load: form.load ? parseFloat(form.load) : null,
          notes: form.notes || null,
        }),
      })

      if (!response.ok) {
        const payload = await response.json().catch(() => ({}))
        throw new Error(payload.detail || 'Errore nel salvataggio della sessione')
      }

      router.push(`/sessions/${params.id}`)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Errore nel salvataggio')
    } finally {
      setSaving(false)
    }
  }

  if (loading || !form) {
    return (
      <div className="container mx-auto px-4 py-8">
        <div className="flex h-64 items-center justify-center text-xl text-gray-600">Caricamento...</div>
      </div>
    )
  }

  return (
    <div className="container mx-auto max-w-3xl px-4 py-8">
      <div className="mb-6">
        <Link href={`/sessions/${params.id}`} className="text-blue-600 hover:text-blue-800">
          ← Torna al dettaglio sessione
        </Link>
      </div>

      <h1 className="mb-6 text-3xl font-bold text-gray-800">Modifica Sessione</h1>

      {error && (
        <div className="mb-6 rounded border border-red-300 bg-red-50 px-4 py-3 text-red-700">{error}</div>
      )}

      <form onSubmit={handleSubmit} className="space-y-6 rounded-lg bg-white p-6 shadow-lg">
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          <div>
            <label className="mb-1 block text-sm font-medium text-gray-700">Team</label>
            <select
              name="team_id"
              value={form.team_id}
              onChange={handleChange}
              className="w-full rounded-md border border-gray-300 px-3 py-2"
            >
              <option value="">Seleziona team</option>
              {teams.map((team) => (
                <option key={team.id} value={team.id}>
                  {team.name}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="mb-1 block text-sm font-medium text-gray-700">Tipo</label>
            <select
              name="type"
              value={form.type}
              onChange={handleChange}
              className="w-full rounded-md border border-gray-300 px-3 py-2"
            >
              <option value="training">Allenamento</option>
              <option value="match">Partita</option>
              <option value="recovery">Recupero</option>
              <option value="other">Altro</option>
            </select>
          </div>
        </div>

        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          <div>
            <label className="mb-1 block text-sm font-medium text-gray-700">Data inizio</label>
            <input
              type="date"
              name="start_date"
              value={form.start_date}
              onChange={handleChange}
              className="w-full rounded-md border border-gray-300 px-3 py-2"
            />
          </div>
          <div>
            <label className="mb-1 block text-sm font-medium text-gray-700">Ora inizio</label>
            <input
              type="time"
              name="start_time"
              value={form.start_time}
              onChange={handleChange}
              className="w-full rounded-md border border-gray-300 px-3 py-2"
            />
          </div>
          <div>
            <label className="mb-1 block text-sm font-medium text-gray-700">Data fine</label>
            <input
              type="date"
              name="end_date"
              value={form.end_date}
              onChange={handleChange}
              className="w-full rounded-md border border-gray-300 px-3 py-2"
            />
          </div>
          <div>
            <label className="mb-1 block text-sm font-medium text-gray-700">Ora fine</label>
            <input
              type="time"
              name="end_time"
              value={form.end_time}
              onChange={handleChange}
              className="w-full rounded-md border border-gray-300 px-3 py-2"
            />
          </div>
        </div>

        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          <div>
            <label className="mb-1 block text-sm font-medium text-gray-700">RPE medio</label>
            <input
              type="number"
              step="0.1"
              min="0"
              max="10"
              name="rpe_avg"
              value={form.rpe_avg}
              onChange={handleChange}
              className="w-full rounded-md border border-gray-300 px-3 py-2"
            />
          </div>
          <div>
            <label className="mb-1 block text-sm font-medium text-gray-700">Load</label>
            <input
              type="number"
              step="0.01"
              min="0"
              name="load"
              value={form.load}
              onChange={handleChange}
              className="w-full rounded-md border border-gray-300 px-3 py-2"
            />
          </div>
        </div>

        <div>
          <label className="mb-1 block text-sm font-medium text-gray-700">Note</label>
          <textarea
            name="notes"
            value={form.notes}
            onChange={handleChange}
            rows={4}
            className="w-full rounded-md border border-gray-300 px-3 py-2"
          />
        </div>

        <div className="flex justify-end gap-3">
          <Link href={`/sessions/${params.id}`} className="rounded-md bg-gray-100 px-4 py-2 text-gray-700">
            Annulla
          </Link>
          <button
            type="submit"
            disabled={!isValid || saving}
            className="rounded-md bg-blue-600 px-4 py-2 text-white disabled:cursor-not-allowed disabled:bg-blue-300"
          >
            {saving ? 'Salvataggio...' : 'Salva modifiche'}
          </button>
        </div>
      </form>
    </div>
  )
}
