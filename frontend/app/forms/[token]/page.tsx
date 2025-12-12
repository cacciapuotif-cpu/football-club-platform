'use client'

import { useEffect, useState } from 'react'
import { useParams } from 'next/navigation'
import {
  getPublicQuestionnaire,
  submitPublicQuestionnaire,
} from '@/lib/api/questionnaires'
import type {
  QuestionnairePublicView,
  QuestionnairePublicItemView,
  QuestionnaireAnswerSubmit,
} from '@/types/questionnaires'

export default function PublicQuestionnaireFormPage() {
  const params = useParams()
  const token = params.token as string

  const [questionnaire, setQuestionnaire] = useState<QuestionnairePublicView | null>(null)
  const [answers, setAnswers] = useState<Record<string, QuestionnaireAnswerSubmit>>({})
  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [success, setSuccess] = useState(false)

  useEffect(() => {
    fetchQuestionnaire()
  }, [token])

  async function fetchQuestionnaire() {
    try {
      setLoading(true)
      setError(null)
      const data = await getPublicQuestionnaire(token)
      setQuestionnaire(data)
    } catch (err: any) {
      console.error('Failed to fetch questionnaire:', err)
      setError(err.response?.data?.detail || 'Token non valido o scaduto')
    } finally {
      setLoading(false)
    }
  }

  function handleAnswerChange(item: QuestionnairePublicItemView, value: string | number) {
    setAnswers((prev) => ({
      ...prev,
      [item.id]: {
        item_id: item.id,
        value_str:
          item.input_type === 'text' || item.input_type === 'likert_5' ? String(value) : null,
        value_num:
          item.input_type.startsWith('scale_') || item.input_type === 'boolean'
            ? Number(value)
            : null,
      },
    }))
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()

    // Validate required fields
    if (questionnaire) {
      const requiredItems = questionnaire.items.filter((i) => i.is_required)
      const missingAnswers = requiredItems.filter((i) => !answers[i.id])

      if (missingAnswers.length > 0) {
        setError('Completa tutti i campi obbligatori')
        return
      }
    }

    try {
      setSubmitting(true)
      setError(null)

      await submitPublicQuestionnaire(token, {
        answers: Object.values(answers),
      })

      setSuccess(true)
    } catch (err: any) {
      console.error('Failed to submit questionnaire:', err)
      setError(err.response?.data?.detail || 'Errore durante il salvataggio')
    } finally {
      setSubmitting(false)
    }
  }

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
      </div>
    )
  }

  if (error && !questionnaire) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50 px-4">
        <div className="max-w-md w-full bg-white rounded-lg shadow-lg p-8 text-center">
          <svg
            className="mx-auto h-12 w-12 text-red-500 mb-4"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"
            />
          </svg>
          <h1 className="text-2xl font-bold text-gray-900 mb-2">Link non valido</h1>
          <p className="text-gray-600">{error}</p>
        </div>
      </div>
    )
  }

  if (success) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50 px-4">
        <div className="max-w-md w-full bg-white rounded-lg shadow-lg p-8 text-center">
          <div className="w-16 h-16 bg-green-100 rounded-full flex items-center justify-center mx-auto mb-4">
            <svg
              className="w-8 h-8 text-green-600"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M5 13l4 4L19 7"
              />
            </svg>
          </div>
          <h1 className="text-2xl font-bold text-gray-900 mb-2">Grazie!</h1>
          <p className="text-gray-600">Le tue risposte sono state salvate con successo.</p>
        </div>
      </div>
    )
  }

  if (!questionnaire) return null

  return (
    <div className="min-h-screen bg-gray-50 py-8 px-4">
      <div className="max-w-2xl mx-auto">
        {/* Header */}
        <div className="bg-white rounded-lg shadow-lg p-6 mb-6">
          <h1 className="text-2xl font-bold text-gray-900 mb-2">{questionnaire.name}</h1>
          {questionnaire.description && (
            <p className="text-gray-600 mb-4">{questionnaire.description}</p>
          )}
          {questionnaire.player_hint && (
            <div className="bg-blue-50 border-l-4 border-blue-500 p-4">
              <p className="text-blue-800">{questionnaire.player_hint}</p>
            </div>
          )}
        </div>

        {/* Form */}
        <form onSubmit={handleSubmit}>
          <div className="space-y-4">
            {questionnaire.items.map((item, index) => (
              <div key={item.id} className="bg-white rounded-lg shadow p-6">
                <label className="block text-sm font-medium text-gray-900 mb-3">
                  {index + 1}. {item.label}
                  {item.is_required && <span className="text-red-500 ml-1">*</span>}
                </label>

                {item.help_text && (
                  <p className="text-sm text-gray-500 mb-3">{item.help_text}</p>
                )}

                {/* Scale 1-10 */}
                {item.input_type === 'scale_1_10' && (
                  <div>
                    <input
                      type="range"
                      min="1"
                      max="10"
                      value={answers[item.id]?.value_num || 5}
                      onChange={(e) => handleAnswerChange(item, Number(e.target.value))}
                      className="w-full h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer"
                    />
                    <div className="flex justify-between text-xs text-gray-500 mt-1">
                      <span>1</span>
                      <span className="font-medium text-lg text-blue-600">
                        {answers[item.id]?.value_num || 5}
                      </span>
                      <span>10</span>
                    </div>
                  </div>
                )}

                {/* Scale 1-5 */}
                {item.input_type === 'scale_1_5' && (
                  <div className="flex gap-2">
                    {[1, 2, 3, 4, 5].map((val) => (
                      <button
                        key={val}
                        type="button"
                        onClick={() => handleAnswerChange(item, val)}
                        className={`flex-1 py-3 rounded-lg border-2 transition-all ${
                          answers[item.id]?.value_num === val
                            ? 'border-blue-500 bg-blue-50 text-blue-700 font-bold'
                            : 'border-gray-300 hover:border-gray-400'
                        }`}
                      >
                        {val}
                      </button>
                    ))}
                  </div>
                )}

                {/* Text */}
                {item.input_type === 'text' && (
                  <textarea
                    value={answers[item.id]?.value_str || ''}
                    onChange={(e) => handleAnswerChange(item, e.target.value)}
                    rows={3}
                    className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                    placeholder="Scrivi qui..."
                  />
                )}

                {/* Boolean */}
                {item.input_type === 'boolean' && (
                  <div className="flex gap-4">
                    <button
                      type="button"
                      onClick={() => handleAnswerChange(item, 1)}
                      className={`flex-1 py-3 rounded-lg border-2 transition-all ${
                        answers[item.id]?.value_num === 1
                          ? 'border-green-500 bg-green-50 text-green-700 font-bold'
                          : 'border-gray-300 hover:border-gray-400'
                      }`}
                    >
                      Sì
                    </button>
                    <button
                      type="button"
                      onClick={() => handleAnswerChange(item, 0)}
                      className={`flex-1 py-3 rounded-lg border-2 transition-all ${
                        answers[item.id]?.value_num === 0
                          ? 'border-red-500 bg-red-50 text-red-700 font-bold'
                          : 'border-gray-300 hover:border-gray-400'
                      }`}
                    >
                      No
                    </button>
                  </div>
                )}
              </div>
            ))}
          </div>

          {/* Error */}
          {error && (
            <div className="mt-6 bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded">
              {error}
            </div>
          )}

          {/* Submit */}
          <button
            type="submit"
            disabled={submitting}
            className="mt-6 w-full bg-blue-600 text-white py-4 rounded-lg hover:bg-blue-700 transition-colors font-medium text-lg disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {submitting ? 'Invio in corso...' : 'Invia Risposte'}
          </button>
        </form>
      </div>
    </div>
  )
}
