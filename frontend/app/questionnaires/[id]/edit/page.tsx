'use client'

import { useEffect, useState } from 'react'
import { useRouter, useParams } from 'next/navigation'
import Link from 'next/link'
import { getQuestionnaire, updateQuestionnaire } from '@/lib/api/questionnaires'
import type { Questionnaire, QuestionnaireArea } from '@/types/questionnaires'

export default function EditQuestionnairePage() {
  const router = useRouter()
  const params = useParams()
  const questionnaireId = params.id as string

  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  // Form fields
  const [name, setName] = useState('')
  const [description, setDescription] = useState('')
  const [area, setArea] = useState<QuestionnaireArea>('psychological')
  const [isActive, setIsActive] = useState(true)

  const areas: { value: QuestionnaireArea; label: string }[] = [
    { value: 'psychological', label: 'Psicologico' },
    { value: 'wellness', label: 'Wellness' },
    { value: 'lifestyle', label: 'Stile di vita' },
    { value: 'nutrition', label: 'Nutrizione' },
    { value: 'recovery', label: 'Recupero' },
    { value: 'motivation', label: 'Motivazione' },
    { value: 'other', label: 'Altro' },
  ]

  useEffect(() => {
    if (questionnaireId) {
      fetchQuestionnaire()
    }
  }, [questionnaireId])

  async function fetchQuestionnaire() {
    try {
      setLoading(true)
      const data = await getQuestionnaire(questionnaireId)

      setName(data.name)
      setDescription(data.description || '')
      setArea(data.area)
      setIsActive(data.is_active)
    } catch (err) {
      console.error('Failed to fetch questionnaire:', err)
      setError('Impossibile caricare il questionario')
    } finally {
      setLoading(false)
    }
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    setError(null)

    if (!name.trim()) {
      setError('Il nome è obbligatorio')
      return
    }

    try {
      setSubmitting(true)

      await updateQuestionnaire(questionnaireId, {
        name,
        description: description || null,
        area,
        is_active: isActive,
      })

      router.push(`/questionnaires/${questionnaireId}`)
    } catch (err: any) {
      console.error('Failed to update questionnaire:', err)
      setError(err.response?.data?.detail || 'Errore durante l\'aggiornamento del questionario')
    } finally {
      setSubmitting(false)
    }
  }

  if (loading) {
    return (
      <div className="container mx-auto px-4 py-8">
        <div className="animate-pulse">
          <div className="h-8 bg-gray-200 rounded w-1/4 mb-8"></div>
          <div className="h-64 bg-gray-200 rounded"></div>
        </div>
      </div>
    )
  }

  return (
    <div className="container mx-auto px-4 py-8 max-w-4xl">
      <div className="flex justify-between items-center mb-8">
        <div>
          <h1 className="text-3xl font-bold text-gray-900 mb-2">Modifica Questionario</h1>
          <p className="text-gray-600">Modifica le informazioni base del questionario</p>
        </div>
        <Link
          href={`/questionnaires/${questionnaireId}`}
          className="px-4 py-2 bg-gray-100 text-gray-700 rounded-lg hover:bg-gray-200 transition-colors"
        >
          ← Indietro
        </Link>
      </div>

      <form onSubmit={handleSubmit} className="space-y-8">
        <div className="bg-white rounded-lg shadow p-6 space-y-4">
          <h2 className="text-xl font-semibold text-gray-900">Informazioni Base</h2>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Nome Questionario *
            </label>
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              placeholder="es. Valutazione Psicologica Settimanale"
              required
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">Descrizione</label>
            <textarea
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              rows={3}
              className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              placeholder="Breve descrizione del questionario..."
            />
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">Area</label>
              <select
                value={area}
                onChange={(e) => setArea(e.target.value as QuestionnaireArea)}
                className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              >
                {areas.map((a) => (
                  <option key={a.value} value={a.value}>
                    {a.label}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">Stato</label>
              <div className="flex items-center h-full">
                <label className="flex items-center cursor-pointer">
                  <input
                    type="checkbox"
                    checked={isActive}
                    onChange={(e) => setIsActive(e.target.checked)}
                    className="w-4 h-4 text-blue-600 rounded focus:ring-2 focus:ring-blue-500"
                  />
                  <span className="ml-2 text-sm text-gray-700">Questionario attivo</span>
                </label>
              </div>
            </div>
          </div>
        </div>

        {error && (
          <div className="bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded">
            {error}
          </div>
        )}

        <div className="flex gap-4">
          <button
            type="submit"
            disabled={submitting}
            className="flex-1 bg-blue-600 text-white py-3 rounded-lg hover:bg-blue-700 transition-colors font-medium disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {submitting ? 'Salvataggio...' : 'Salva Modifiche'}
          </button>
          <Link
            href={`/questionnaires/${questionnaireId}`}
            className="px-6 py-3 bg-gray-100 text-gray-700 rounded-lg hover:bg-gray-200 transition-colors font-medium text-center"
          >
            Annulla
          </Link>
        </div>
      </form>

      <div className="mt-8 p-4 bg-yellow-50 border border-yellow-200 rounded-lg text-sm text-yellow-800">
        <p className="font-medium mb-2">⚠️ Nota importante:</p>
        <p>
          Al momento è possibile modificare solo le informazioni base del questionario (nome,
          descrizione, area, stato). Per modificare le domande, sarà necessario creare un nuovo
          questionario.
        </p>
      </div>
    </div>
  )
}
