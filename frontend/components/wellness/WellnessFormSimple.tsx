'use client'

import { useState } from 'react'
import { useRouter } from 'next/navigation'

interface WellnessFormSimpleProps {
  playerId: string
  playerName?: string
  onSuccess?: () => void
  onCancel?: () => void
}

export default function WellnessFormSimple({
  playerId,
  playerName,
  onSuccess,
  onCancel
}: WellnessFormSimpleProps) {
  const router = useRouter()
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [success, setSuccess] = useState(false)

  // Form state - 3 domande core
  const [wellnessScore, setWellnessScore] = useState(7)
  const [sleepHours, setSleepHours] = useState(7.0)
  const [muscleSoreness, setMuscleSoreness] = useState(3)

  const getWellnessEmoji = (score: number) => {
    if (score <= 3) return '😫'
    if (score <= 5) return '😐'
    if (score <= 7) return '🙂'
    if (score <= 9) return '😊'
    return '🤩'
  }

  const getSorenessLabel = (score: number) => {
    if (score <= 2) return 'Nessun dolore'
    if (score <= 4) return 'Dolori lievi'
    if (score <= 6) return 'Dolori moderati'
    if (score <= 8) return 'Dolori intensi'
    return 'Dolori molto forti'
  }

  const getSleepQuality = (hours: number) => {
    if (hours < 6) return { emoji: '😴', label: 'Poco sonno', color: 'text-red-500' }
    if (hours < 7) return { emoji: '😪', label: 'Sotto-ottimale', color: 'text-yellow-500' }
    if (hours <= 9) return { emoji: '✅', label: 'Ottimo', color: 'text-green-500' }
    return { emoji: '💤', label: 'Troppo sonno', color: 'text-blue-500' }
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)
    setError(null)

    try {
      // Map wellness score to fatigue (inverse)
      const fatigueRating = 11 - wellnessScore

      // Estimate sleep quality from hours
      let sleepQuality = 3 // Normal
      if (sleepHours < 5) sleepQuality = 1
      else if (sleepHours < 6) sleepQuality = 2
      else if (sleepHours >= 7 && sleepHours <= 9) sleepQuality = 5
      else if (sleepHours > 9) sleepQuality = 4

      const apiData = {
        date: new Date().toISOString().split('T')[0],
        player_id: playerId,
        sleep_hours: sleepHours,
        sleep_quality: sleepQuality,
        doms_rating: muscleSoreness,
        fatigue_rating: fatigueRating,
        source: 'app'
      }

      const token = localStorage.getItem('access_token')
      const headers: HeadersInit = {
        'Content-Type': 'application/json',
      }

      if (process.env.NEXT_PUBLIC_SKIP_AUTH !== 'true' && token) {
        headers['Authorization'] = `Bearer ${token}`
      }

      const response = await fetch('http://localhost:8000/api/v1/wellness', {
        method: 'POST',
        headers,
        body: JSON.stringify(apiData),
      })

      if (!response.ok) {
        const errorData = await response.json()
        throw new Error(errorData.detail || 'Errore nella creazione dei dati wellness')
      }

      setSuccess(true)

      // Auto-close success message after 2 seconds
      setTimeout(() => {
        if (onSuccess) {
          onSuccess()
        } else {
          router.push('/wellness')
        }
      }, 2000)

    } catch (err) {
      setError(err instanceof Error ? err.message : 'Errore sconosciuto')
    } finally {
      setLoading(false)
    }
  }

  // Success state
  if (success) {
    return (
      <div className="bg-green-50 border-2 border-green-200 rounded-xl p-8 text-center animate-fade-in">
        <div className="text-6xl mb-4">✅</div>
        <h3 className="text-2xl font-bold text-green-700 mb-2">Dati registrati!</h3>
        <p className="text-green-600">Grazie per aver compilato il check-in giornaliero</p>

        <div className="mt-6 p-4 bg-white rounded-lg">
          <p className="text-sm text-gray-600 mb-2">Riepilogo:</p>
          <div className="flex justify-center gap-6 text-sm">
            <div>
              <span className="text-2xl">{getWellnessEmoji(wellnessScore)}</span>
              <p className="font-medium">{wellnessScore}/10</p>
            </div>
            <div>
              <span className="text-2xl">💤</span>
              <p className="font-medium">{sleepHours}h</p>
            </div>
            <div>
              <span className="text-2xl">{muscleSoreness <= 3 ? '✅' : '😣'}</span>
              <p className="font-medium">{muscleSoreness}/10</p>
            </div>
          </div>
        </div>
      </div>
    )
  }

  const sleepInfo = getSleepQuality(sleepHours)

  return (
    <div className="bg-white rounded-xl shadow-lg p-6 md:p-8 max-w-2xl mx-auto">
      {/* Header */}
      <div className="mb-6">
        <h2 className="text-2xl font-bold text-gray-800 mb-2">
          Check-in Giornaliero
        </h2>
        {playerName && (
          <p className="text-gray-600">
            👤 {playerName}
          </p>
        )}
        <p className="text-sm text-gray-500 mt-1">
          3 domande veloci • Meno di 30 secondi
        </p>
      </div>

      {error && (
        <div className="bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded-lg mb-6">
          {error}
        </div>
      )}

      <form onSubmit={handleSubmit} className="space-y-8">
        {/* Domanda 1: Come ti senti? */}
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <label className="text-lg font-semibold text-gray-800">
              1. Come ti senti oggi?
            </label>
            <span className="text-5xl">{getWellnessEmoji(wellnessScore)}</span>
          </div>

          <input
            type="range"
            min="1"
            max="10"
            step="1"
            value={wellnessScore}
            onChange={(e) => setWellnessScore(parseInt(e.target.value))}
            className="w-full h-3 bg-gradient-to-r from-red-400 via-yellow-400 to-green-400 rounded-lg appearance-none cursor-pointer slider"
          />

          <div className="flex justify-between text-sm">
            <span className="text-red-600 font-medium">Malissimo (1)</span>
            <span className="text-2xl font-bold text-gray-800">{wellnessScore}/10</span>
            <span className="text-green-600 font-medium">Perfetto (10)</span>
          </div>
        </div>

        {/* Domanda 2: Ore di sonno */}
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <label className="text-lg font-semibold text-gray-800">
              2. Quante ore hai dormito?
            </label>
            <span className="text-3xl">{sleepInfo.emoji}</span>
          </div>

          <div className="flex items-center gap-4">
            <input
              type="number"
              step="0.5"
              min="0"
              max="24"
              value={sleepHours}
              onChange={(e) => setSleepHours(parseFloat(e.target.value) || 0)}
              className="w-32 px-4 py-3 text-2xl font-bold text-center border-2 border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            />
            <span className="text-lg text-gray-600">ore</span>
            <span className={`ml-auto text-sm font-medium ${sleepInfo.color}`}>
              {sleepInfo.label}
            </span>
          </div>

          <input
            type="range"
            min="0"
            max="12"
            step="0.5"
            value={sleepHours}
            onChange={(e) => setSleepHours(parseFloat(e.target.value))}
            className="w-full h-2 bg-blue-200 rounded-lg appearance-none cursor-pointer"
          />
        </div>

        {/* Domanda 3: Dolori muscolari */}
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <label className="text-lg font-semibold text-gray-800">
              3. Hai dolori muscolari?
            </label>
            <span className="text-3xl">{muscleSoreness <= 3 ? '✅' : '😣'}</span>
          </div>

          <input
            type="range"
            min="1"
            max="10"
            step="1"
            value={muscleSoreness}
            onChange={(e) => setMuscleSoreness(parseInt(e.target.value))}
            className="w-full h-3 bg-gradient-to-r from-green-400 via-yellow-400 to-red-400 rounded-lg appearance-none cursor-pointer slider"
          />

          <div className="flex justify-between text-sm">
            <span className="text-green-600 font-medium">Nessuno (1)</span>
            <div className="text-center">
              <p className="text-2xl font-bold text-gray-800">{muscleSoreness}/10</p>
              <p className="text-xs text-gray-500">{getSorenessLabel(muscleSoreness)}</p>
            </div>
            <span className="text-red-600 font-medium">Forti (10)</span>
          </div>
        </div>

        {/* Buttons */}
        <div className="flex gap-4 pt-6 border-t border-gray-200">
          {onCancel && (
            <button
              type="button"
              onClick={onCancel}
              className="flex-1 px-6 py-3 border-2 border-gray-300 rounded-lg text-gray-700 font-medium hover:bg-gray-50 transition-colors"
            >
              Annulla
            </button>
          )}
          <button
            type="submit"
            disabled={loading}
            className="flex-1 px-6 py-3 bg-blue-600 text-white rounded-lg font-medium hover:bg-blue-700 transition-colors disabled:bg-gray-400 disabled:cursor-not-allowed shadow-lg shadow-blue-500/30"
          >
            {loading ? (
              <span className="flex items-center justify-center gap-2">
                <svg className="animate-spin h-5 w-5" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none"/>
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"/>
                </svg>
                Invio...
              </span>
            ) : (
              '✅ Invia Check-in'
            )}
          </button>
        </div>
      </form>

      <style jsx>{`
        .slider::-webkit-slider-thumb {
          appearance: none;
          width: 24px;
          height: 24px;
          border-radius: 50%;
          background: white;
          border: 3px solid #2563eb;
          cursor: pointer;
          box-shadow: 0 2px 8px rgba(0,0,0,0.2);
        }

        .slider::-moz-range-thumb {
          width: 24px;
          height: 24px;
          border-radius: 50%;
          background: white;
          border: 3px solid #2563eb;
          cursor: pointer;
          box-shadow: 0 2px 8px rgba(0,0,0,0.2);
        }

        @keyframes fade-in {
          from {
            opacity: 0;
            transform: translateY(10px);
          }
          to {
            opacity: 1;
            transform: translateY(0);
          }
        }

        .animate-fade-in {
          animation: fade-in 0.3s ease-out;
        }
      `}</style>
    </div>
  )
}
