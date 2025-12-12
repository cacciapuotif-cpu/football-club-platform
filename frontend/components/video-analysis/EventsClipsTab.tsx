'use client'

import { useState } from 'react'

type VideoEventType = 'goal' | 'shot' | 'foul' | 'yellow_card' | 'red_card' | 'other'

interface MockEvent {
  id: string
  type: VideoEventType
  timestamp: number
  title: string
  player?: string
}

export default function EventsClipsTab() {
  const [events] = useState<MockEvent[]>([
    { id: '1', type: 'goal', timestamp: 245, title: 'Gol di Mario Rossi', player: 'Mario Rossi' },
    { id: '2', type: 'shot', timestamp: 512, title: 'Tiro di Luigi Bianchi', player: 'Luigi Bianchi' },
    { id: '3', type: 'yellow_card', timestamp: 1024, title: 'Ammonizione Paolo Verdi' },
    { id: '4', type: 'goal', timestamp: 2145, title: 'Gol di Giovanni Neri', player: 'Giovanni Neri' },
  ])

  const [selectedEvents, setSelectedEvents] = useState<Set<string>>(new Set())
  const [preSeconds, setPreSeconds] = useState(5)
  const [postSeconds, setPostSeconds] = useState(5)

  const formatTime = (seconds: number) => {
    const mins = Math.floor(seconds / 60)
    const secs = seconds % 60
    return `${mins}:${String(secs).padStart(2, '0')}`
  }

  const getEventIcon = (type: VideoEventType) => {
    const icons: Record<VideoEventType, string> = {
      goal: '⚽',
      shot: '🎯',
      foul: '🚫',
      yellow_card: '🟨',
      red_card: '🟥',
      other: '📌',
    }
    return icons[type] || '📌'
  }

  const toggleEvent = (eventId: string) => {
    const newSelected = new Set(selectedEvents)
    if (newSelected.has(eventId)) {
      newSelected.delete(eventId)
    } else {
      newSelected.add(eventId)
    }
    setSelectedEvents(newSelected)
  }

  const handleGenerateClips = () => {
    if (selectedEvents.size === 0) {
      alert('Seleziona almeno un evento per generare clip')
      return
    }
    alert(`Generazione di ${selectedEvents.size} clip in corso... (Pre: ${preSeconds}s, Post: ${postSeconds}s)`)
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-xl font-semibold text-gray-800">Eventi & Clip Generator</h2>
        <button
          type="button"
          className="inline-flex items-center rounded-md bg-green-600 px-4 py-2 text-sm font-semibold text-white shadow-sm hover:bg-green-700"
        >
          <span className="mr-2">➕</span>
          Aggiungi Evento Manuale
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Events Timeline */}
        <div className="lg:col-span-2">
          <div className="bg-white rounded-lg shadow p-6">
            <h3 className="text-sm font-semibold text-gray-700 mb-4">Timeline Eventi</h3>

            <div className="space-y-3">
              {events.map((event) => (
                <div
                  key={event.id}
                  className={`flex items-center justify-between p-3 rounded-lg border-2 transition-colors cursor-pointer ${
                    selectedEvents.has(event.id)
                      ? 'border-blue-500 bg-blue-50'
                      : 'border-gray-200 hover:border-gray-300'
                  }`}
                  onClick={() => toggleEvent(event.id)}
                >
                  <div className="flex items-center gap-3 flex-1">
                    <input
                      type="checkbox"
                      checked={selectedEvents.has(event.id)}
                      onChange={() => toggleEvent(event.id)}
                      className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                    />
                    <div className="flex items-center gap-2">
                      <span className="text-2xl">{getEventIcon(event.type)}</span>
                      <div>
                        <p className="text-sm font-medium text-gray-900">{event.title}</p>
                        {event.player && (
                          <p className="text-xs text-gray-500">Giocatore: {event.player}</p>
                        )}
                      </div>
                    </div>
                  </div>

                  <div className="flex items-center gap-4">
                    <span className="text-sm font-mono text-gray-600">
                      {formatTime(event.timestamp)}
                    </span>
                    <button
                      type="button"
                      className="text-blue-600 hover:text-blue-800 text-sm"
                      onClick={(e) => {
                        e.stopPropagation()
                        alert(`Vai al timestamp ${formatTime(event.timestamp)} nel video player`)
                      }}
                    >
                      ▶ Vai
                    </button>
                  </div>
                </div>
              ))}
            </div>

            {events.length === 0 && (
              <div className="text-center py-8">
                <p className="text-sm text-gray-500">Nessun evento registrato per questo video.</p>
              </div>
            )}
          </div>
        </div>

        {/* Clip Generator */}
        <div className="lg:col-span-1">
          <div className="bg-white rounded-lg shadow p-6 sticky top-4">
            <h3 className="text-sm font-semibold text-gray-700 mb-4">🎬 Genera Clip</h3>

            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Eventi selezionati
                </label>
                <div className="bg-gray-50 rounded p-3 text-center">
                  <span className="text-2xl font-bold text-blue-600">{selectedEvents.size}</span>
                  <p className="text-xs text-gray-500 mt-1">eventi</p>
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Secondi prima evento
                </label>
                <input
                  type="number"
                  min="0"
                  max="30"
                  value={preSeconds}
                  onChange={(e) => setPreSeconds(Number(e.target.value))}
                  className="w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Secondi dopo evento
                </label>
                <input
                  type="number"
                  min="0"
                  max="30"
                  value={postSeconds}
                  onChange={(e) => setPostSeconds(Number(e.target.value))}
                  className="w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
                />
              </div>

              <div className="pt-2">
                <button
                  type="button"
                  onClick={handleGenerateClips}
                  disabled={selectedEvents.size === 0}
                  className="w-full inline-flex justify-center items-center rounded-md bg-blue-600 px-4 py-2 text-sm font-semibold text-white shadow-sm hover:bg-blue-700 disabled:bg-gray-300 disabled:cursor-not-allowed"
                >
                  <span className="mr-2">✂️</span>
                  Genera {selectedEvents.size > 0 && `${selectedEvents.size} `}Clip
                </button>
              </div>
            </div>

            <div className="mt-6 pt-6 border-t border-gray-200">
              <h4 className="text-xs font-semibold text-gray-700 mb-3">Clip Generati</h4>
              <div className="space-y-2">
                <div className="bg-gray-50 rounded p-2">
                  <p className="text-xs font-medium text-gray-700">Gol di Mario Rossi</p>
                  <p className="text-xs text-gray-500">10s • Completato</p>
                  <button className="text-xs text-blue-600 hover:underline mt-1">Download</button>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <div className="mt-6 bg-blue-50 border border-blue-200 rounded-md p-4">
        <h3 className="text-sm font-semibold text-blue-900 mb-2">ℹ️ Come usare il Clip Generator</h3>
        <ul className="text-sm text-blue-800 space-y-1 list-disc list-inside">
          <li>Seleziona uno o più eventi dalla timeline (checkbox)</li>
          <li>Configura i secondi prima/dopo evento da includere nella clip</li>
          <li>Clicca "Genera Clip" per avviare l'elaborazione</li>
          <li>Le clip saranno disponibili per download e condivisione</li>
        </ul>
      </div>
    </div>
  )
}
