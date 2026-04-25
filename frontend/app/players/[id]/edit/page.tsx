'use client'

import { useState, useEffect } from 'react'
import { useRouter, useParams } from 'next/navigation'
import Link from 'next/link'
import { API_URL } from '@/lib/api'

interface Team {
  id: string
  name: string
  category: string
}

export default function EditPlayerPage() {
  const router = useRouter()
  const params = useParams()
  const playerId = params.id as string

  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [teams, setTeams] = useState<Team[]>([])
  const [formData, setFormData] = useState({
    first_name: '',
    last_name: '',
    team_id: '',
  })

  useEffect(() => {
    loadPlayer()
    loadTeams()
  }, [playerId])

  const loadPlayer = async () => {
    try {
      setLoading(true)
      const response = await fetch(`${API_URL}/players/${playerId}`)
      if (!response.ok) throw new Error('Giocatore non trovato')
      const player = await response.json()
      setFormData({
        first_name: player.first_name || '',
        last_name: player.last_name || '',
        team_id: player.team_id || '',
      })
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Errore nel caricamento')
    } finally {
      setLoading(false)
    }
  }

  const loadTeams = async () => {
    try {
      const response = await fetch(`${API_URL}/teams/`)
      if (response.ok) {
        const data = await response.json()
        setTeams(data.teams || [])
      }
    } catch (err) {
      console.error('Error loading teams:', err)
    }
  }

  const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => {
    setFormData(prev => ({ ...prev, [e.target.name]: e.target.value }))
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setSaving(true)
    setError(null)

    try {
      const apiData = {
        ...formData,
        team_id: formData.team_id || null,
      }

      const response = await fetch(`${API_URL}/players/${playerId}`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(apiData),
      })

      if (!response.ok) {
        const errorData = await response.json()
        throw new Error(errorData.detail || 'Errore aggiornamento')
      }

      router.push('/players')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Errore sconosciuto')
    } finally {
      setSaving(false)
    }
  }

  if (loading) {
    return (
      <div className="container mx-auto px-4 py-8">
        <div className="flex justify-center items-center h-64">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
        </div>
      </div>
    )
  }

  return (
    <div className="container mx-auto px-4 py-8 max-w-2xl">
      <div className="mb-6">
        <Link href="/players" style={{ color: '#185FA5', textDecoration: 'none' }}>
          Torna alla lista
        </Link>
      </div>

      <h1 className="text-3xl font-bold text-gray-800 mb-6">
        Modifica Giocatore: {formData.first_name} {formData.last_name}
      </h1>

      {error && (
        <div className="bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded mb-6">
          {error}
        </div>
      )}

      <form onSubmit={handleSubmit} className="bg-white rounded-lg shadow-lg p-6 space-y-6">
        <div style={{ background: '#E6F1FB', borderLeft: '4px solid #185FA5', padding: 16, borderRadius: 8 }}>
          <h2 className="text-xl font-semibold text-gray-800 mb-3">Squadra</h2>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Seleziona Squadra
            </label>
            <select
              name="team_id"
              value={formData.team_id}
              onChange={handleChange}
              className="w-full px-3 py-2 border border-gray-300 rounded-md bg-white"
              style={{ borderColor: '#D3D1C7' }}
            >
              <option value="">Nessuna squadra</option>
              {teams.map(team => (
                <option key={team.id} value={team.id}>
                  {team.name} {team.category ? `(${team.category})` : ''}
                </option>
              ))}
            </select>
            {formData.team_id && (
              <p className="mt-2 text-sm text-gray-600">
                Squadra attuale: {teams.find(t => t.id === formData.team_id)?.name || 'Sconosciuta'}
              </p>
            )}
          </div>
        </div>

        <div>
          <h2 className="text-xl font-semibold text-gray-800 mb-4 border-b pb-2">Dati Base</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Nome *
              </label>
              <input
                type="text"
                name="first_name"
                value={formData.first_name}
                onChange={handleChange}
                required
                className="w-full px-3 py-2 border border-gray-300 rounded-md"
                style={{ borderColor: '#D3D1C7' }}
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Cognome *
              </label>
              <input
                type="text"
                name="last_name"
                value={formData.last_name}
                onChange={handleChange}
                required
                className="w-full px-3 py-2 border border-gray-300 rounded-md"
                style={{ borderColor: '#D3D1C7' }}
              />
            </div>
          </div>
        </div>

        <div className="flex justify-end gap-4 pt-4">
          <Link
            href="/players"
            className="px-6 py-2 border border-gray-300 rounded-lg text-gray-700 hover:bg-gray-50 transition-colors"
          >
            Annulla
          </Link>
          <button
            type="submit"
            disabled={saving}
            className="px-6 py-2 text-white rounded-lg transition-colors disabled:bg-gray-400 disabled:cursor-not-allowed"
            style={{ background: '#185FA5' }}
          >
            {saving ? 'Salvataggio...' : 'Salva Modifiche'}
          </button>
        </div>
      </form>
    </div>
  )
}
