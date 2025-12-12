'use client'

import { useState, useEffect } from 'react'
import { useRouter, useParams } from 'next/navigation'
import Link from 'next/link'
import { Season } from '@/types/team'

export default function EditTeamPage() {
  const router = useRouter()
  const params = useParams()
  const teamId = params.id as string

  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [seasons, setSeasons] = useState<Season[]>([])
  const [formData, setFormData] = useState({
    name: '',
    category: '',
    season_id: '',
  })

  useEffect(() => {
    loadTeam()
    loadSeasons()
  }, [teamId])

  const loadTeam = async () => {
    try {
      setLoading(true)
      const token = localStorage.getItem('access_token')

      const headers: HeadersInit = {
        'Content-Type': 'application/json',
      }

      if (process.env.NEXT_PUBLIC_SKIP_AUTH !== 'true' && token) {
        headers['Authorization'] = `Bearer ${token}`
      }

      const response = await fetch(`http://localhost:8000/api/v1/teams/${teamId}`, {
        headers,
      })

      if (!response.ok) {
        throw new Error('Squadra non trovata')
      }

      const team = await response.json()
      setFormData({
        name: team.name || '',
        category: team.category || '',
        season_id: team.season_id || '',
      })
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Errore nel caricamento')
    } finally {
      setLoading(false)
    }
  }

  const loadSeasons = async () => {
    try {
      const token = localStorage.getItem('access_token')

      const headers: HeadersInit = {
        'Content-Type': 'application/json',
      }

      if (process.env.NEXT_PUBLIC_SKIP_AUTH !== 'true' && token) {
        headers['Authorization'] = `Bearer ${token}`
      }

      const response = await fetch('http://localhost:8000/api/v1/teams/seasons/', {
        headers,
      })

      if (response.ok) {
        const data = await response.json()
        setSeasons(data)
      }
    } catch (err) {
      console.error('Errore nel caricamento delle stagioni:', err)
    }
  }

  const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => {
    const { name, value } = e.target
    setFormData(prev => ({ ...prev, [name]: value }))
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()

    if (!formData.name.trim()) {
      setError('Il nome della squadra è obbligatorio')
      return
    }

    setSaving(true)
    setError(null)

    try {
      const token = localStorage.getItem('access_token')

      const headers: HeadersInit = {
        'Content-Type': 'application/json',
      }

      if (process.env.NEXT_PUBLIC_SKIP_AUTH !== 'true' && token) {
        headers['Authorization'] = `Bearer ${token}`
      }

      const payload: any = {
        name: formData.name.trim(),
      }

      if (formData.category.trim()) {
        payload.category = formData.category.trim()
      }

      if (formData.season_id) {
        payload.season_id = formData.season_id
      }

      const response = await fetch(`http://localhost:8000/api/v1/teams/${teamId}`, {
        method: 'PUT',
        headers,
        body: JSON.stringify(payload),
      })

      if (!response.ok) {
        const errorData = await response.json()
        throw new Error(errorData.detail || 'Errore durante l\'aggiornamento')
      }

      router.push('/teams')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Errore durante l\'aggiornamento')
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
        <Link href="/teams" className="text-blue-600 hover:text-blue-800 font-medium">
          ← Torna alla lista squadre
        </Link>
      </div>

      <div className="mb-6">
        <h1 className="text-3xl font-bold text-gray-800 mb-2">Modifica Squadra</h1>
        <p className="text-gray-600">Aggiorna i dati della squadra</p>
      </div>

      {error && (
        <div className="bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded mb-6">
          {error}
        </div>
      )}

      <form onSubmit={handleSubmit} className="bg-white rounded-lg shadow p-6 space-y-6">
        {/* Nome Squadra */}
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            Nome Squadra <span className="text-red-500">*</span>
          </label>
          <input
            type="text"
            name="name"
            value={formData.name}
            onChange={handleChange}
            required
            placeholder="es: U17 Aurora, Prima Squadra"
            className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </div>

        {/* Categoria */}
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            Categoria
          </label>
          <input
            type="text"
            name="category"
            value={formData.category}
            onChange={handleChange}
            placeholder="es: U15, U17, U19, Serie D, Primavera"
            className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
          <p className="mt-1 text-sm text-gray-500">
            Opzionale: Categoria o livello della squadra
          </p>
        </div>

        {/* Stagione */}
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            Stagione
          </label>
          <select
            name="season_id"
            value={formData.season_id}
            onChange={handleChange}
            className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            <option value="">Nessuna stagione</option>
            {seasons.map((season) => (
              <option key={season.id} value={season.id}>
                {season.name} {season.is_active ? '(Attiva)' : ''}
              </option>
            ))}
          </select>
          <p className="mt-1 text-sm text-gray-500">
            Opzionale: Associa la squadra a una stagione
          </p>
        </div>

        {/* Buttons */}
        <div className="flex justify-end gap-4 pt-4 border-t">
          <Link
            href="/teams"
            className="px-6 py-2 border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors font-medium text-gray-700"
          >
            Annulla
          </Link>
          <button
            type="submit"
            disabled={saving}
            className="bg-blue-600 text-white px-6 py-2 rounded-lg hover:bg-blue-700 transition-colors font-medium disabled:bg-gray-400 disabled:cursor-not-allowed"
          >
            {saving ? 'Salvataggio...' : 'Salva Modifiche'}
          </button>
        </div>
      </form>
    </div>
  )
}

