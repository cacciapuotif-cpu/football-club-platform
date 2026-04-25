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
        <h2 className="text-xl font-semibold text-[#1A1917]">Eventi & Clip Generator</h2>
        <button
          type="button"
          className="inline-flex items-center rounded-lg bg-[#3B6D11] px-4 py-2 text-sm font-semibold text-[#EAF3DE] shadow-sm hover:bg-[#27500A]"
        >
          <span className="mr-2">➕</span>
          Aggiungi Evento Manuale
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Events Timeline */}
        <div className="lg:col-span-2">
          <div className="rounded-xl border border-[#D3D1C7] bg-white p-6 shadow-sm">
            <h3 className="mb-4 text-sm font-semibold text-[#5F5E5A]">Timeline Eventi</h3>

            <div className="space-y-3">
              {events.map((event) => (
                <div
                  key={event.id}
                  className={`flex items-center justify-between p-3 rounded-lg border-2 transition-colors cursor-pointer ${
                    selectedEvents.has(event.id)
                      ? 'border-[#185FA5] bg-[#E6F1FB]'
                      : 'border-[#D3D1C7] hover:border-[#C8DDF4]'
                  }`}
                  onClick={() => toggleEvent(event.id)}
                >
                  <div className="flex items-center gap-3 flex-1">
                    <input
                      type="checkbox"
                      checked={selectedEvents.has(event.id)}
                      onChange={() => toggleEvent(event.id)}
                      className="rounded border-[#D3D1C7] text-[#185FA5] focus:ring-[#185FA5]"
                    />
                    <div className="flex items-center gap-2">
                      <span className="text-2xl">{getEventIcon(event.type)}</span>
                      <div>
                        <p className="text-sm font-medium text-[#1A1917]">{event.title}</p>
                        {event.player && (
                          <p className="text-xs text-[#888780]">Giocatore: {event.player}</p>
                        )}
                      </div>
                    </div>
                  </div>

                  <div className="flex items-center gap-4">
                    <span className="text-sm font-mono text-[#5F5E5A]">
                      {formatTime(event.timestamp)}
                    </span>
                    <button
                      type="button"
                      className="text-sm text-[#185FA5] hover:text-[#0C447C]"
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
                  <p className="text-sm text-[#888780]">Nessun evento registrato per questo video.</p>
              </div>
            )}
          </div>
        </div>

        {/* Clip Generator */}
        <div className="lg:col-span-1">
          <div className="sticky top-4 rounded-xl border border-[#D3D1C7] bg-white p-6 shadow-sm">
            <h3 className="mb-4 text-sm font-semibold text-[#5F5E5A]">🎬 Genera Clip</h3>

            <div className="space-y-4">
              <div>
                <label className="mb-2 block text-sm font-medium text-[#5F5E5A]">
                  Eventi selezionati
                </label>
                <div className="rounded-lg border border-[#D3D1C7] bg-[#F8F7F4] p-3 text-center">
                  <span className="text-2xl font-mono font-bold text-[#185FA5]">{selectedEvents.size}</span>
                  <p className="mt-1 text-xs text-[#888780]">eventi</p>
                </div>
              </div>

              <div>
                <label className="mb-1 block text-sm font-medium text-[#5F5E5A]">
                  Secondi prima evento
                </label>
                <input
                  type="number"
                  min="0"
                  max="30"
                  value={preSeconds}
                  onChange={(e) => setPreSeconds(Number(e.target.value))}
                  className="w-full rounded-lg border border-[#D3D1C7] shadow-sm focus:border-[#3B6D11] focus:ring-[#EAF3DE]"
                />
              </div>

              <div>
                <label className="mb-1 block text-sm font-medium text-[#5F5E5A]">
                  Secondi dopo evento
                </label>
                <input
                  type="number"
                  min="0"
                  max="30"
                  value={postSeconds}
                  onChange={(e) => setPostSeconds(Number(e.target.value))}
                  className="w-full rounded-lg border border-[#D3D1C7] shadow-sm focus:border-[#3B6D11] focus:ring-[#EAF3DE]"
                />
              </div>

              <div className="pt-2">
                <button
                  type="button"
                  onClick={handleGenerateClips}
                  disabled={selectedEvents.size === 0}
                  className="inline-flex w-full items-center justify-center rounded-lg bg-[#185FA5] px-4 py-2 text-sm font-semibold text-white shadow-sm hover:bg-[#0C447C] disabled:cursor-not-allowed disabled:bg-[#D3D1C7]"
                >
                  <span className="mr-2">✂️</span>
                  Genera {selectedEvents.size > 0 && `${selectedEvents.size} `}Clip
                </button>
              </div>
            </div>

            <div className="mt-6 border-t border-[#D3D1C7] pt-6">
              <h4 className="mb-3 text-xs font-semibold text-[#5F5E5A]">Clip Generati</h4>
              <div className="space-y-2">
                <div className="rounded-lg border border-[#D3D1C7] bg-[#F8F7F4] p-2">
                  <p className="text-xs font-medium text-[#1A1917]">Gol di Mario Rossi</p>
                  <p className="text-xs text-[#888780]">10s • Completato</p>
                  <button className="mt-1 text-xs text-[#185FA5] hover:underline">Download</button>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <div className="mt-6 rounded-xl border border-[#C8DDF4] bg-[#E6F1FB] p-4">
        <h3 className="mb-2 text-sm font-semibold text-[#0C447C]">ℹ️ Come usare il Clip Generator</h3>
        <ul className="list-inside list-disc space-y-1 text-sm text-[#0C447C]">
          <li>Seleziona uno o più eventi dalla timeline (checkbox)</li>
          <li>Configura i secondi prima/dopo evento da includere nella clip</li>
          <li>Clicca "Genera Clip" per avviare l'elaborazione</li>
          <li>Le clip saranno disponibili per download e condivisione</li>
        </ul>
      </div>
    </div>
  )
}
