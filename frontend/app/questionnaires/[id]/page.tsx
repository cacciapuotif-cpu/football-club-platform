'use client'

import { useEffect, useState } from 'react'
import { useRouter, useParams } from 'next/navigation'
import Link from 'next/link'
import { getQuestionnaire } from '@/lib/api/questionnaires'
import type { Questionnaire } from '@/types/questionnaires'

export default function QuestionnaireDetailPage() {
  const router = useRouter()
  const params = useParams()
  const questionnaireId = params.id as string

  const [questionnaire, setQuestionnaire] = useState<Questionnaire | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (questionnaireId) {
      fetchQuestionnaire()
    }
  }, [questionnaireId])

  async function fetchQuestionnaire() {
    try {
      setLoading(true)
      const data = await getQuestionnaire(questionnaireId)
      setQuestionnaire(data)
    } catch (err) {
      console.error('Failed to fetch questionnaire:', err)
      setError('Impossibile caricare il questionario')
    } finally {
      setLoading(false)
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

  if (error || !questionnaire) {
    return (
      <div className="container mx-auto px-4 py-8">
        <div className="bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded">
          {error || 'Questionario non trovato'}
        </div>
        <Link href="/questionnaires" className="mt-4 inline-block text-blue-600 hover:underline">
          ← Torna ai questionari
        </Link>
      </div>
    )
  }

  const areaLabels: Record<string, string> = {
    psychological: 'Psicologico',
    wellness: 'Wellness',
    lifestyle: 'Stile di vita',
    nutrition: 'Nutrizione',
    recovery: 'Recupero',
    motivation: 'Motivazione',
    other: 'Altro',
  }

  const inputTypeLabels: Record<string, string> = {
    scale_1_10: 'Scala 1-10',
    scale_1_5: 'Scala 1-5',
    boolean: 'Sì/No',
    text: 'Testo libero',
    likert_5: 'Likert 5 punti',
    number: 'Numero',
  }

  return (
    <div className="container mx-auto px-4 py-8 max-w-4xl">
      <div className="flex justify-between items-center mb-8">
        <div>
          <h1 className="text-3xl font-bold text-gray-900 mb-2">{questionnaire.name}</h1>
          <div className="flex items-center gap-3">
            <span
              className={`px-2 py-1 text-xs font-semibold rounded-full ${
                questionnaire.is_active
                  ? 'bg-green-100 text-green-800'
                  : 'bg-gray-100 text-gray-800'
              }`}
            >
              {questionnaire.is_active ? 'Attivo' : 'Inattivo'}
            </span>
            <span className="text-sm text-gray-600">
              Area: {areaLabels[questionnaire.area]}
            </span>
          </div>
        </div>
        <div className="flex gap-3">
          <button
            onClick={() => router.push(`/questionnaires/${questionnaireId}/edit`)}
            className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
          >
            ✏️ Modifica
          </button>
          <Link
            href="/questionnaires"
            className="px-4 py-2 bg-gray-100 text-gray-700 rounded-lg hover:bg-gray-200 transition-colors"
          >
            ← Indietro
          </Link>
        </div>
      </div>

      {questionnaire.description && (
        <div className="bg-gray-50 rounded-lg p-4 mb-6">
          <p className="text-gray-700">{questionnaire.description}</p>
        </div>
      )}

      <div className="bg-white rounded-lg shadow p-6">
        <h2 className="text-xl font-semibold text-gray-900 mb-4">
          Domande ({questionnaire.items.length})
        </h2>

        <div className="space-y-4">
          {questionnaire.items
            .sort((a, b) => a.order_index - b.order_index)
            .map((item, index) => (
              <div key={item.id} className="border border-gray-200 rounded-lg p-4">
                <div className="flex items-start justify-between mb-2">
                  <div className="flex-1">
                    <div className="flex items-center gap-2 mb-1">
                      <span className="text-sm font-medium text-gray-500">
                        Domanda {index + 1}
                      </span>
                      {item.is_required && (
                        <span className="text-xs bg-red-100 text-red-800 px-2 py-0.5 rounded">
                          Obbligatoria
                        </span>
                      )}
                    </div>
                    <p className="text-gray-900 font-medium">{item.label}</p>
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-3 mt-3 text-sm">
                  <div>
                    <span className="text-gray-500">Codice:</span>{' '}
                    <span className="font-mono bg-gray-100 px-2 py-1 rounded">{item.code}</span>
                  </div>
                  <div>
                    <span className="text-gray-500">Tipo:</span>{' '}
                    <span className="text-gray-700">{inputTypeLabels[item.input_type]}</span>
                  </div>
                </div>

                {item.help_text && (
                  <div className="mt-2 text-sm text-gray-600 italic">{item.help_text}</div>
                )}
              </div>
            ))}
        </div>
      </div>

      <div className="mt-6 p-4 bg-blue-50 border border-blue-200 rounded-lg text-sm text-blue-800">
        <p>
          <strong>📊 Statistiche:</strong> Questo questionario ha {questionnaire.items.length}{' '}
          domande. Clicca su "Modifica" per aggiungere, rimuovere o modificare le domande.
        </p>
      </div>
    </div>
  )
}
