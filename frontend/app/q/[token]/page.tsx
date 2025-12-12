'use client'

import { useEffect, useState } from 'react'
import { useParams, useRouter } from 'next/navigation'
import { http } from '@/lib/http'

interface PlayerOption {
  id: string
  name: string
}

interface QuestionnaireItem {
  id: string
  label: string
  code: string
  input_type: string
  order_index: number
  help_text: string | null
  is_required: boolean
}

interface QuestionnaireData {
  name: string
  description: string | null
  area: string
  player_hint: string | null
  requires_player_selection: boolean
  available_players: PlayerOption[]
  items: QuestionnaireItem[]
}

interface Answer {
  item_id: string
  value_str?: string
  value_num?: number
}

export default function PublicQuestionnairePage() {
  const params = useParams()
  const router = useRouter()
  const token = params.token as string

  const [questionnaire, setQuestionnaire] = useState<QuestionnaireData | null>(null)
  const [selectedPlayer, setSelectedPlayer] = useState<string>('')
  const [answers, setAnswers] = useState<Record<string, Answer>>({})
  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [success, setSuccess] = useState(false)

  useEffect(() => {
    if (token) {
      loadQuestionnaire()
    }
  }, [token])

  const loadQuestionnaire = async () => {
    try {
      setLoading(true)
      setError(null)
      const response = await http.get<QuestionnaireData>(`/questionnaires/public/${token}`)
      setQuestionnaire(response.data)
    } catch (err: any) {
      console.error('Error loading questionnaire:', err)
      setError(err.response?.data?.detail || 'Failed to load questionnaire. Link may be invalid or expired.')
    } finally {
      setLoading(false)
    }
  }

  const handleAnswerChange = (item: QuestionnaireItem, value: string) => {
    const answer: Answer = {
      item_id: item.id,
    }

    if (item.input_type === 'SLIDER' || item.input_type === 'NUMBER') {
      answer.value_num = parseFloat(value) || 0
    } else {
      answer.value_str = value
    }

    setAnswers(prev => ({
      ...prev,
      [item.id]: answer,
    }))
  }

  const validateForm = (): boolean => {
    if (!questionnaire) return false

    // Check player selection if required
    if (questionnaire.requires_player_selection && !selectedPlayer) {
      setError('Please select your name from the list')
      return false
    }

    // Check required fields
    for (const item of questionnaire.items) {
      if (item.is_required && !answers[item.id]) {
        setError(`Please answer: ${item.label}`)
        return false
      }
    }

    return true
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()

    if (!validateForm()) {
      return
    }

    try {
      setSubmitting(true)
      setError(null)

      const payload: any = {
        answers: Object.values(answers),
      }

      // Add player_id if required
      if (questionnaire?.requires_player_selection) {
        payload.player_id = selectedPlayer
      }

      await http.post(`/questionnaires/public/${token}/submit`, payload)

      setSuccess(true)
    } catch (err: any) {
      console.error('Error submitting questionnaire:', err)
      setError(err.response?.data?.detail || 'Failed to submit. Please try again.')
      setSubmitting(false)
    }
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100 flex items-center justify-center p-4">
        <div className="bg-white rounded-2xl shadow-xl p-8 max-w-md w-full text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto mb-4"></div>
          <p className="text-gray-600">Loading questionnaire...</p>
        </div>
      </div>
    )
  }

  if (error && !questionnaire) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-red-50 to-pink-100 flex items-center justify-center p-4">
        <div className="bg-white rounded-2xl shadow-xl p-8 max-w-md w-full text-center">
          <div className="text-red-600 mb-4">
            <svg className="w-16 h-16 mx-auto" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
            </svg>
          </div>
          <h2 className="text-2xl font-bold text-gray-900 mb-2">Error</h2>
          <p className="text-gray-600">{error}</p>
        </div>
      </div>
    )
  }

  if (success) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-green-50 to-emerald-100 flex items-center justify-center p-4">
        <div className="bg-white rounded-2xl shadow-xl p-8 max-w-md w-full text-center">
          <div className="text-green-600 mb-4">
            <svg className="w-16 h-16 mx-auto" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          </div>
          <h2 className="text-2xl font-bold text-gray-900 mb-2">Thank You!</h2>
          <p className="text-gray-600 mb-6">Your responses have been saved successfully.</p>
          <p className="text-sm text-gray-500">You can now close this page.</p>
        </div>
      </div>
    )
  }

  if (!questionnaire) return null

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100 py-8 px-4 sm:px-6 lg:px-8">
      <div className="max-w-2xl mx-auto">
        <div className="bg-white rounded-2xl shadow-xl overflow-hidden">
          {/* Header */}
          <div className="bg-gradient-to-r from-blue-600 to-indigo-600 px-6 py-8 sm:px-8">
            <h1 className="text-2xl sm:text-3xl font-bold text-white mb-2">
              {questionnaire.name}
            </h1>
            {questionnaire.description && (
              <p className="text-blue-100">{questionnaire.description}</p>
            )}
            {questionnaire.player_hint && (
              <p className="text-white font-medium mt-3 bg-white/20 rounded-lg px-4 py-2">
                {questionnaire.player_hint}
              </p>
            )}
          </div>

          {/* Form */}
          <form onSubmit={handleSubmit} className="px-6 py-8 sm:px-8 space-y-6">
            {/* Player Selection */}
            {questionnaire.requires_player_selection && (
              <div className="pb-6 border-b border-gray-200">
                <label className="block text-sm font-semibold text-gray-900 mb-3">
                  Select Your Name *
                </label>
                <select
                  value={selectedPlayer}
                  onChange={(e) => setSelectedPlayer(e.target.value)}
                  className="w-full px-4 py-3 text-lg border-2 border-gray-300 rounded-xl focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all"
                  required
                >
                  <option value="">-- Choose your name --</option>
                  {questionnaire.available_players.map(player => (
                    <option key={player.id} value={player.id}>
                      {player.name}
                    </option>
                  ))}
                </select>
              </div>
            )}

            {/* Questions */}
            {questionnaire.items.map((item, index) => (
              <div key={item.id} className="space-y-2">
                <label className="block">
                  <span className="text-sm font-semibold text-gray-900">
                    {index + 1}. {item.label}
                    {item.is_required && <span className="text-red-500 ml-1">*</span>}
                  </span>
                  {item.help_text && (
                    <span className="block text-xs text-gray-500 mt-1">{item.help_text}</span>
                  )}
                </label>

                {/* Text Input */}
                {item.input_type === 'TEXT' && (
                  <input
                    type="text"
                    value={answers[item.id]?.value_str || ''}
                    onChange={(e) => handleAnswerChange(item, e.target.value)}
                    required={item.is_required}
                    className="w-full px-4 py-3 border-2 border-gray-300 rounded-xl focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all"
                    placeholder="Type your answer..."
                  />
                )}

                {/* Text Area */}
                {item.input_type === 'TEXT_AREA' && (
                  <textarea
                    value={answers[item.id]?.value_str || ''}
                    onChange={(e) => handleAnswerChange(item, e.target.value)}
                    required={item.is_required}
                    rows={3}
                    className="w-full px-4 py-3 border-2 border-gray-300 rounded-xl focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all resize-none"
                    placeholder="Type your answer..."
                  />
                )}

                {/* Number Input */}
                {item.input_type === 'NUMBER' && (
                  <input
                    type="number"
                    step="0.1"
                    value={answers[item.id]?.value_num !== undefined ? answers[item.id].value_num : ''}
                    onChange={(e) => handleAnswerChange(item, e.target.value)}
                    required={item.is_required}
                    className="w-full px-4 py-3 border-2 border-gray-300 rounded-xl focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all"
                    placeholder="Enter a number..."
                  />
                )}

                {/* Slider */}
                {item.input_type === 'SLIDER' && (
                  <div className="space-y-2">
                    <input
                      type="range"
                      min="0"
                      max="10"
                      step="1"
                      value={answers[item.id]?.value_num !== undefined ? answers[item.id].value_num : 5}
                      onChange={(e) => handleAnswerChange(item, e.target.value)}
                      required={item.is_required}
                      className="w-full h-3 bg-gray-200 rounded-lg appearance-none cursor-pointer accent-blue-600"
                    />
                    <div className="flex justify-between text-xs text-gray-600">
                      <span>0</span>
                      <span className="font-semibold text-lg text-blue-600">
                        {answers[item.id]?.value_num !== undefined ? answers[item.id].value_num : 5}
                      </span>
                      <span>10</span>
                    </div>
                  </div>
                )}
              </div>
            ))}

            {/* Error Message */}
            {error && (
              <div className="bg-red-50 border-2 border-red-200 rounded-xl p-4">
                <p className="text-red-800 text-sm font-medium">{error}</p>
              </div>
            )}

            {/* Submit Button */}
            <button
              type="submit"
              disabled={submitting}
              className="w-full bg-gradient-to-r from-blue-600 to-indigo-600 text-white font-bold py-4 px-6 rounded-xl hover:from-blue-700 hover:to-indigo-700 focus:outline-none focus:ring-4 focus:ring-blue-300 disabled:opacity-50 disabled:cursor-not-allowed transition-all transform hover:scale-[1.02] active:scale-[0.98] text-lg shadow-lg"
            >
              {submitting ? (
                <span className="flex items-center justify-center">
                  <svg className="animate-spin -ml-1 mr-3 h-5 w-5 text-white" fill="none" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                  </svg>
                  Submitting...
                </span>
              ) : (
                'Submit Questionnaire'
              )}
            </button>

            <p className="text-xs text-center text-gray-500 mt-4">
              Your responses will be saved securely and used to improve your training program.
            </p>
          </form>
        </div>

        {/* Footer */}
        <div className="text-center mt-6">
          <p className="text-sm text-gray-600">
            Powered by <span className="font-semibold">Football Club Platform</span>
          </p>
        </div>
      </div>
    </div>
  )
}
