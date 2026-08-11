'use client'

import { FormEvent, useEffect, useState } from 'react'
import { Bot, DatabaseZap, Send } from 'lucide-react'
import { askAnchoredAssistant } from '@/lib/api/insights'
import { resolveAthleteId } from '@/lib/api/readiness'
import { http } from '@/lib/http'
import type { AnchoredAssistantAnswer } from '@/types/insights'
import type { PlayerBasic } from '@/types/player'

type Props = {
  teamId: string
}

const QUICK_PROMPTS = [
  'Qual è la readiness?',
  'Ci sono insight gated oggi?',
  'È disponibile una proiezione?',
]

export function AnchoredAssistant({ teamId }: Props) {
  const [players, setPlayers] = useState<PlayerBasic[]>([])
  const [playerId, setPlayerId] = useState('')
  const [prompt, setPrompt] = useState('')
  const [answer, setAnswer] = useState<AnchoredAssistantAnswer | null>(null)
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    const controller = new AbortController()
    http.get<PlayerBasic[]>('/players', {
      params: { limit: 300, is_active: true },
      signal: controller.signal,
    })
      .then((response) => setPlayers(Array.isArray(response.data) ? response.data : []))
      .catch(() => setPlayers([]))
    return () => controller.abort()
  }, [])

  const submit = async (event?: FormEvent) => {
    event?.preventDefault()
    const cleanPrompt = prompt.trim()
    if (!cleanPrompt || loading) return
    setLoading(true)
    setAnswer(null)
    try {
      const athleteId = playerId ? await resolveAthleteId(playerId) : null
      setAnswer(await askAnchoredAssistant({
        team_id: teamId,
        athlete_id: athleteId,
        prompt: cleanPrompt,
      }))
    } catch {
      setAnswer({
        status: 'no_data',
        answer: 'Nessun dato.',
        caveats: ['Il servizio dei dati validati non è disponibile.'],
        evidence: [],
      })
    } finally {
      setLoading(false)
    }
  }

  return (
    <section id="assistant" aria-labelledby="assistant-title" className="rounded-xl border border-[#D3D1C7] bg-white p-5 shadow-sm">
      <div className="flex items-start gap-3">
        <div className="rounded-lg bg-[#E6F1FB] p-2 text-[#0C447C]"><Bot aria-hidden="true" size={20} /></div>
        <div>
          <h2 id="assistant-title" className="text-lg font-semibold text-[#1A1917]">Assistente NextGoal</h2>
          <p className="mt-1 text-sm text-[#5F5E5A]">
            Risponde solo da readiness, forecast validato e insight gated. Fuori da questi dati: “Nessun dato”.
          </p>
        </div>
      </div>

      <form onSubmit={submit} className="mt-5 space-y-3">
        <label className="block text-sm font-medium text-[#1A1917]">
          Atleta, se la domanda è individuale
          <select className="ng-select mt-1 w-full" value={playerId} onChange={(event) => setPlayerId(event.target.value)}>
            <option value="">Nessun atleta selezionato</option>
            {players.map((player) => (
              <option key={player.id} value={player.id}>{player.first_name} {player.last_name}</option>
            ))}
          </select>
        </label>
        <label className="block text-sm font-medium text-[#1A1917]">
          Domanda
          <textarea
            value={prompt}
            onChange={(event) => setPrompt(event.target.value)}
            maxLength={400}
            rows={3}
            className="mt-1 w-full rounded-lg border border-[#B4B2A9] px-3 py-2 text-sm focus:border-[#185FA5] focus:outline-none focus:ring-2 focus:ring-[#C8DDF4]"
            placeholder="Chiedi readiness, proiezione o insight di oggi"
          />
        </label>
        <div className="flex flex-wrap gap-2">
          {QUICK_PROMPTS.map((quickPrompt) => (
            <button key={quickPrompt} type="button" className="ng-btn" onClick={() => setPrompt(quickPrompt)}>{quickPrompt}</button>
          ))}
        </div>
        <button type="submit" className="ng-btn ng-btn-primary" disabled={!prompt.trim() || loading}>
          <Send aria-hidden="true" size={14} /> {loading ? 'Verifica dati…' : 'Chiedi'}
        </button>
      </form>

      {answer ? (
        <div role="status" aria-live="polite" className={`mt-5 rounded-lg border p-4 ${answer.status === 'grounded' ? 'border-[#CFE1BA] bg-[#EAF3DE]' : 'border-[#D3D1C7] bg-[#F1EFE8]'}`}>
          <div className="flex items-start gap-2">
            {answer.status === 'no_data' ? <DatabaseZap aria-hidden="true" className="mt-0.5 shrink-0" size={17} /> : <Bot aria-hidden="true" className="mt-0.5 shrink-0" size={17} />}
            <p className="text-sm font-medium text-[#1A1917]">{answer.answer}</p>
          </div>
          {answer.caveats.map((caveat) => <p key={caveat} className="mt-2 text-xs text-[#5F5E5A]">{caveat}</p>)}
          {answer.evidence.length > 0 ? (
            <ul aria-label="Dati usati" className="mt-3 flex flex-wrap gap-2">
              {answer.evidence.map((item) => (
                <li key={`${item.kind}-${item.status}`} className="rounded-full border border-[#B4B2A9] bg-white px-2 py-1 text-xs text-[#444441]">
                  {item.label} · {item.status}
                </li>
              ))}
            </ul>
          ) : null}
        </div>
      ) : null}
    </section>
  )
}
