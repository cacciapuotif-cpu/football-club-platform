'use client'

import { useState } from 'react'
import { useRouter } from 'next/navigation'
import Link from 'next/link'
import { http } from '@/lib/http'
import type { QuestionnaireArea, InputType } from '@/types/questionnaires'

interface QuestionnaireItemForm {
  id: string
  label: string
  code: string
  input_type: InputType
  order_index: number
  help_text: string
  is_required: boolean
}

export default function NewQuestionnairePage() {
  const router = useRouter()

  // Questionnaire basic info
  const [name, setName] = useState('')
  const [description, setDescription] = useState('')
  const [area, setArea] = useState<QuestionnaireArea>('psychological')
  const [isActive, setIsActive] = useState(true)

  // Items
  const [items, setItems] = useState<QuestionnaireItemForm[]>([])
  const [nextItemId, setNextItemId] = useState(1)

  // UI state
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const areas: { value: QuestionnaireArea; label: string }[] = [
    { value: 'psychological', label: 'Psicologico' },
    { value: 'wellness', label: 'Wellness' },
    { value: 'lifestyle', label: 'Stile di vita' },
    { value: 'nutrition', label: 'Nutrizione' },
    { value: 'recovery', label: 'Recupero' },
    { value: 'motivation', label: 'Motivazione' },
    { value: 'other', label: 'Altro' },
  ]

  const inputTypes: { value: InputType; label: string }[] = [
    { value: 'scale_1_10', label: 'Scala 1-10' },
    { value: 'scale_1_5', label: 'Scala 1-5' },
    { value: 'boolean', label: 'Sì/No' },
    { value: 'text', label: 'Testo libero' },
    { value: 'likert_5', label: 'Likert 5 punti' },
  ]

  function addItem() {
    const newItem: QuestionnaireItemForm = {
      id: `temp_${nextItemId}`,
      label: '',
      code: '',
      input_type: 'scale_1_10',
      order_index: items.length,
      help_text: '',
      is_required: true,
    }
    setItems([...items, newItem])
    setNextItemId(nextItemId + 1)
  }

  function removeItem(id: string) {
    const filtered = items.filter((item) => item.id !== id)
    // Reorder
    const reordered = filtered.map((item, index) => ({ ...item, order_index: index }))
    setItems(reordered)
  }

  function updateItem(id: string, field: keyof QuestionnaireItemForm, value: any) {
    setItems((prev) =>
      prev.map((item) => (item.id === id ? { ...item, [field]: value } : item))
    )
  }

  function moveItemUp(index: number) {
    if (index === 0) return
    const newItems = [...items]
    ;[newItems[index - 1], newItems[index]] = [newItems[index], newItems[index - 1]]
    // Update order_index
    newItems.forEach((item, idx) => (item.order_index = idx))
    setItems(newItems)
  }

  function moveItemDown(index: number) {
    if (index === items.length - 1) return
    const newItems = [...items]
    ;[newItems[index], newItems[index + 1]] = [newItems[index + 1], newItems[index]]
    // Update order_index
    newItems.forEach((item, idx) => (item.order_index = idx))
    setItems(newItems)
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    setError(null)

    // Validation
    if (!name.trim()) {
      setError('Il nome è obbligatorio')
      return
    }

    if (items.length === 0) {
      setError('Aggiungi almeno una domanda')
      return
    }

    // Validate items
    for (const item of items) {
      if (!item.label.trim()) {
        setError('Tutte le domande devono avere un testo')
        return
      }
      if (!item.code.trim()) {
        setError('Tutte le domande devono avere un codice')
        return
      }
    }

    try {
      setSubmitting(true)

      const payload = {
        name,
        description: description || null,
        area,
        is_active: isActive,
        items: items.map(({ id, ...item }) => item), // Remove temp id
      }

      await http.post('/questionnaires/', payload)

      router.push('/questionnaires')
    } catch (err: any) {
      console.error('Failed to create questionnaire:', err)
      setError(err.response?.data?.detail || 'Errore durante la creazione del questionario')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="container mx-auto px-4 py-8 max-w-4xl">
      <div className="flex justify-between items-center mb-8">
        <div>
          <h1 className="text-3xl font-bold text-gray-900 mb-2">Nuovo Questionario</h1>
          <p className="text-gray-600">Crea un questionario personalizzato per i tuoi atleti</p>
        </div>
        <Link
          href="/questionnaires"
          className="px-4 py-2 bg-gray-100 text-gray-700 rounded-lg hover:bg-gray-200 transition-colors"
        >
          ← Indietro
        </Link>
      </div>

      <form onSubmit={handleSubmit} className="space-y-8">
        {/* Basic Info */}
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

        {/* Items */}
        <div className="bg-white rounded-lg shadow p-6">
          <div className="flex justify-between items-center mb-4">
            <h2 className="text-xl font-semibold text-gray-900">Domande ({items.length})</h2>
            <button
              type="button"
              onClick={addItem}
              className="px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 transition-colors text-sm font-medium"
            >
              + Aggiungi Domanda
            </button>
          </div>

          {items.length === 0 ? (
            <div className="text-center py-12 text-gray-400">
              <p>Nessuna domanda ancora</p>
              <p className="text-sm mt-2">Clicca su "Aggiungi Domanda" per iniziare</p>
            </div>
          ) : (
            <div className="space-y-4">
              {items.map((item, index) => (
                <div key={item.id} className="border border-gray-200 rounded-lg p-4 space-y-3">
                  <div className="flex items-center justify-between">
                    <span className="text-sm font-medium text-gray-500">Domanda {index + 1}</span>
                    <div className="flex gap-2">
                      <button
                        type="button"
                        onClick={() => moveItemUp(index)}
                        disabled={index === 0}
                        className="px-2 py-1 text-gray-600 hover:text-gray-900 disabled:opacity-30 disabled:cursor-not-allowed"
                        title="Sposta su"
                      >
                        ↑
                      </button>
                      <button
                        type="button"
                        onClick={() => moveItemDown(index)}
                        disabled={index === items.length - 1}
                        className="px-2 py-1 text-gray-600 hover:text-gray-900 disabled:opacity-30 disabled:cursor-not-allowed"
                        title="Sposta giù"
                      >
                        ↓
                      </button>
                      <button
                        type="button"
                        onClick={() => removeItem(item.id)}
                        className="px-2 py-1 text-red-600 hover:text-red-800"
                        title="Rimuovi"
                      >
                        ✕
                      </button>
                    </div>
                  </div>

                  <div>
                    <input
                      type="text"
                      value={item.label}
                      onChange={(e) => updateItem(item.id, 'label', e.target.value)}
                      className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 text-sm"
                      placeholder="Testo della domanda *"
                      required
                    />
                  </div>

                  <div className="grid grid-cols-3 gap-3">
                    <div>
                      <input
                        type="text"
                        value={item.code}
                        onChange={(e) =>
                          updateItem(item.id, 'code', e.target.value.toUpperCase())
                        }
                        className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 text-sm"
                        placeholder="CODICE *"
                        required
                      />
                    </div>

                    <div>
                      <select
                        value={item.input_type}
                        onChange={(e) =>
                          updateItem(item.id, 'input_type', e.target.value as InputType)
                        }
                        className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 text-sm"
                      >
                        {inputTypes.map((type) => (
                          <option key={type.value} value={type.value}>
                            {type.label}
                          </option>
                        ))}
                      </select>
                    </div>

                    <div className="flex items-center">
                      <label className="flex items-center cursor-pointer">
                        <input
                          type="checkbox"
                          checked={item.is_required}
                          onChange={(e) => updateItem(item.id, 'is_required', e.target.checked)}
                          className="w-4 h-4 text-blue-600 rounded focus:ring-2 focus:ring-blue-500"
                        />
                        <span className="ml-2 text-sm text-gray-700">Obbligatoria</span>
                      </label>
                    </div>
                  </div>

                  <div>
                    <input
                      type="text"
                      value={item.help_text}
                      onChange={(e) => updateItem(item.id, 'help_text', e.target.value)}
                      className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 text-sm"
                      placeholder="Testo di aiuto (opzionale)"
                    />
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Error */}
        {error && (
          <div className="bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded">
            {error}
          </div>
        )}

        {/* Submit */}
        <div className="flex gap-4">
          <button
            type="submit"
            disabled={submitting}
            className="flex-1 bg-blue-600 text-white py-3 rounded-lg hover:bg-blue-700 transition-colors font-medium disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {submitting ? 'Creazione...' : 'Crea Questionario'}
          </button>
          <Link
            href="/questionnaires"
            className="px-6 py-3 bg-gray-100 text-gray-700 rounded-lg hover:bg-gray-200 transition-colors font-medium text-center"
          >
            Annulla
          </Link>
        </div>
      </form>

      {/* Helper */}
      <div className="mt-8 p-4 bg-blue-50 border border-blue-200 rounded-lg text-sm text-blue-800">
        <p className="font-medium mb-2">💡 Suggerimenti:</p>
        <ul className="list-disc list-inside space-y-1">
          <li>Usa codici maiuscoli significativi (es. MOOD, STRESS, CONFIDENCE)</li>
          <li>I codici MOOD, STRESS, CONFIDENCE vengono sincronizzati automaticamente con analytics</li>
          <li>Ordina le domande con i bottoni ↑ ↓</li>
          <li>Scala 1-10 è ideale per valutazioni psicologiche</li>
        </ul>
      </div>
    </div>
  )
}
