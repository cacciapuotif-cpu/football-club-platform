'use client'

import { useEffect, useState, useMemo } from 'react'
import { useSearchParams, useRouter, usePathname } from 'next/navigation'
import { API_URL } from '@/lib/api'

type Team = {
  id: string
  name: string
  category?: string | null
}

type TeamPickerProps = {
  /**
   * Callback chiamato quando cambia la selezione del team.
   * Riceve il teamId selezionato (o null se deselezionato).
   */
  onTeamChange?: (teamId: string | null) => void

  /**
   * ID del team pre-selezionato (controlled mode).
   * Se fornito, il componente funziona in modalità controllata.
   */
  selectedTeamId?: string | null

  /**
   * Se true, la selezione viene sincronizzata con il query param ?teamId=
   * Default: true
   */
  syncWithUrl?: boolean

  /**
   * Classe CSS aggiuntiva per il container
   */
  className?: string
}

export default function TeamPicker({
  onTeamChange,
  selectedTeamId,
  syncWithUrl = true,
  className = '',
}: TeamPickerProps) {
  const router = useRouter()
  const pathname = usePathname()
  const params = useSearchParams()

  const [teams, setTeams] = useState<Team[] | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [internalSelection, setInternalSelection] = useState<string | null>(null)

  // Determina se il componente è in modalità controllata
  const isControlled = selectedTeamId !== undefined
  const currentSelection = isControlled ? selectedTeamId : internalSelection

  // Carica teams dall'API
  useEffect(() => {
    let active = true

    const loadTeams = async () => {
      try {
        setLoading(true)
        setError(null)

        const token = typeof window !== 'undefined' && process.env.NEXT_PUBLIC_SKIP_AUTH !== 'true'
          ? window.localStorage.getItem('access_token')
          : null

        const headers: HeadersInit = {
          'Content-Type': 'application/json',
        }

        if (token) {
          headers['Authorization'] = `Bearer ${token}`
        }

        const response = await fetch(`${API_URL}/teams/`, {
          headers,
          credentials: 'include',
        })

        if (!active) return

        if (response.ok) {
          const data = await response.json()
          // L'API ritorna { teams: [...], total, page, ... }
          const teamsList = data?.teams || data?.items || []
          setTeams(teamsList)
        } else {
          const message = `Unable to load teams (${response.status})`
          console.error(`[TeamPicker] ${message}`)
          setError(message)
          setTeams([])
        }
      } catch (err) {
        if (!active) return

        console.error('[TeamPicker] Error loading teams:', err)
        setError('Unable to load teams')
        setTeams([])
      } finally {
        if (active) {
          setLoading(false)
        }
      }
    }

    loadTeams()

    return () => {
      active = false
    }
  }, [])

  // Inizializza selezione da query param se syncWithUrl è attivo
  useEffect(() => {
    if (syncWithUrl && !isControlled) {
      const qTeam = params.get('teamId')
      setInternalSelection(qTeam || null)
    }
  }, [params, syncWithUrl, isControlled])

  // Handler per il cambio selezione
  const handleChange = (id: string) => {
    const newValue = id === '' ? null : id

    // Aggiorna stato interno se non controllato
    if (!isControlled) {
      setInternalSelection(newValue)
    }

    // Callback esterno
    if (onTeamChange) {
      onTeamChange(newValue)
    }

    // Sync con URL se abilitato
    if (syncWithUrl && typeof window !== 'undefined') {
      const url = new URL(window.location.href)
      if (newValue) {
        url.searchParams.set('teamId', newValue)
      } else {
        url.searchParams.delete('teamId')
      }
      router.push(pathname + '?' + url.searchParams.toString())
    }
  }

  // Loading state
  if (loading) {
    return (
      <div className={`bg-gray-50 border-b border-gray-200 ${className}`}>
        <div className="mx-auto max-w-7xl px-4 py-3">
          <div className="h-10 w-64 animate-pulse rounded bg-gray-200" />
        </div>
      </div>
    )
  }

  // Error state (comunque mostra fallback se presente)
  if (error && (!teams || teams.length === 0)) {
    return (
      <div className={`bg-red-50 border-b border-red-200 ${className}`}>
        <div className="mx-auto max-w-7xl px-4 py-3">
          <p className="text-sm text-red-600">{error}</p>
        </div>
      </div>
    )
  }

  // Empty state
  if (!teams || teams.length === 0) {
    return (
      <div className={`bg-yellow-50 border-b border-yellow-200 ${className}`}>
        <div className="mx-auto max-w-7xl px-4 py-3">
          <p className="text-sm text-gray-600">
            No teams available for your profile.
          </p>
        </div>
      </div>
    )
  }

  // Render del picker
  return (
    <div className={`bg-white border-b border-gray-200 shadow-sm ${className}`}>
      <div className="mx-auto max-w-7xl px-4 py-3">
        <div className="flex items-center gap-3">
          <label htmlFor="team-picker-select" className="text-sm font-medium text-gray-700">
            Select team:
          </label>
          <select
            id="team-picker-select"
            className="w-64 rounded-md border border-gray-300 bg-white px-3 py-2 text-sm focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
            value={currentSelection ?? ''}
            onChange={(e) => handleChange(e.target.value)}
          >
            <option value="">— Select —</option>
            {teams.map((team) => (
              <option key={team.id} value={team.id}>
                {team.category ? `${team.name} • ${team.category}` : team.name}
              </option>
            ))}
          </select>
          {teams.length > 0 && (
            <span className="text-xs text-gray-500">
              ({teams.length} team{teams.length !== 1 ? 's' : ''} available)
            </span>
          )}
        </div>
      </div>
    </div>
  )
}
