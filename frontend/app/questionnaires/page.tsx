'use client'

import { useEffect, useMemo, useState } from 'react'
import { ClipboardList, MessageCircleMore, ShieldCheck } from 'lucide-react'
import {
  getDispatchSummary,
  getWhatsAppCapability,
  listCanonicalQuestionnaires,
} from '@/lib/api/questionnaires'
import { fetchTeams } from '@/lib/api/teams'
import type {
  CanonicalQuestionnaire,
  DispatchSummary,
  WhatsAppCapability,
} from '@/types/questionnaires'

interface Team {
  id: string
  name: string
}

const accentByQuestionnaire: Record<string, string> = {
  'Wellness giornaliero': '#3B6D11',
  'sRPE post-sessione': '#185FA5',
}

function inputTypeLabel(value: string) {
  switch (value) {
    case 'likert5':
      return 'scala 1–5'
    case 'cr10':
      return 'scala 0–10'
    default:
      return value.replaceAll('_', ' ')
  }
}

export default function QuestionnairesPage() {
  const [questionnaires, setQuestionnaires] = useState<CanonicalQuestionnaire[]>([])
  const [teams, setTeams] = useState<Team[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [selected, setSelected] = useState<CanonicalQuestionnaire | null>(null)
  const [dispatchSummary, setDispatchSummary] = useState<DispatchSummary | null>(null)
  const [dispatchUnavailable, setDispatchUnavailable] = useState(false)
  const [whatsAppCapability, setWhatsAppCapability] = useState<WhatsAppCapability | null>(null)

  useEffect(() => {
    const load = async () => {
      try {
        setLoading(true)
        const [questionnaireList, teamList, capability] = await Promise.all([
          listCanonicalQuestionnaires(),
          fetchTeams().catch(() => []),
          getWhatsAppCapability().catch(() => null),
        ])
        setQuestionnaires(questionnaireList)
        setTeams(teamList)
        setSelected(questionnaireList[0] || null)
        setWhatsAppCapability(capability)
        const team = teamList[0]
        if (team) {
          try {
            setDispatchSummary(await getDispatchSummary(team.id, '7d'))
          } catch {
            setDispatchUnavailable(true)
          }
        }
      } catch (loadError) {
        setError(loadError instanceof Error ? loadError.message : 'Errore nel caricamento dei questionari')
      } finally {
        setLoading(false)
      }
    }
    void load()
  }, [])

  const activeCount = useMemo(() => questionnaires.filter((item) => item.is_active).length, [questionnaires])
  const noDispatchYet = dispatchSummary !== null
    && dispatchSummary.response_rate === null
    && dispatchSummary.sent === 0
    && dispatchSummary.failed === 0
    && dispatchSummary.opted_out === 0

  const formattedResponseRate = dispatchSummary?.response_rate === null || dispatchSummary?.response_rate === undefined
    ? null
    : new Intl.NumberFormat('it-IT', { style: 'percent', maximumFractionDigits: 1 }).format(dispatchSummary.response_rate)

  return (
    <div className="ng-page" style={{ maxWidth: 1200 }}>
      <header
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'flex-start',
          gap: 16,
          flexWrap: 'wrap',
          marginBottom: 24,
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <h1 className="page-title" style={{ color: 'var(--ng-green-600)' }}>
            Questionari
          </h1>
          <span className="ng-pill ng-status-optimal-pill">{activeCount} attivi</span>
        </div>
        <div className="inline-flex items-center gap-2 rounded-full border border-[#CFE1BA] bg-[#EAF3DE] px-3 py-2 text-xs font-semibold text-[#27500A]">
          <ShieldCheck aria-hidden="true" size={15} />
          Definizioni canoniche · nessuna risposta demo
        </div>
      </header>

      {error ? (
        <div className="ng-card" style={{ marginBottom: 20, padding: 14, borderColor: '#F7C1C1', background: 'var(--ng-red-50)', color: 'var(--ng-red-800)' }}>
          {error}
        </div>
      ) : null}

      {loading ? (
        <div className="ng-card" style={{ padding: 24, textAlign: 'center', fontSize: 13, color: 'var(--ng-gray-400)' }}>
          Caricamento questionari...
        </div>
      ) : (
        <>
        <section aria-labelledby="dispatch-loop-title" className="ng-card" style={{ marginBottom: 20, padding: 18 }}>
          <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: 14, flexWrap: 'wrap' }}>
            <div style={{ display: 'flex', alignItems: 'flex-start', gap: 10 }}>
              <MessageCircleMore aria-hidden="true" size={20} color="var(--ng-green-600)" />
              <div>
                <h2 id="dispatch-loop-title" style={{ fontSize: 16, fontWeight: 600, color: 'var(--ng-gray-900)' }}>Loop WhatsApp · ultimi 7 giorni</h2>
                <p style={{ marginTop: 4, fontSize: 12, color: 'var(--ng-gray-400)' }}>Solo target aggregati; retry dello stesso invio contati una volta.</p>
              </div>
            </div>
            {teams[0] ? <span className="ng-pill">{teams[0].name}</span> : null}
          </div>

          {!teams[0] ? (
            <p role="status" style={{ marginTop: 16, fontSize: 13, color: 'var(--ng-gray-600)' }}>Nessuna squadra autorizzata.</p>
          ) : dispatchUnavailable || !dispatchSummary ? (
            <p role="status" style={{ marginTop: 16, fontSize: 13, color: 'var(--ng-gray-600)' }}>Riepilogo invii non disponibile.</p>
          ) : noDispatchYet ? (
            <p role="status" style={{ marginTop: 16, fontSize: 14, fontWeight: 600, color: 'var(--ng-gray-700)' }}>nessun invio ancora</p>
          ) : (
            <dl style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(120px, 1fr))', gap: 10, marginTop: 16 }}>
              {[
                ['Inviati', dispatchSummary.sent],
                ['Consegnati', dispatchSummary.delivered ?? 'non disponibile'],
                ['Opt-out', dispatchSummary.opted_out],
                ['Falliti', dispatchSummary.failed],
                ['Risposte', dispatchSummary.responded],
                ['Tasso risposta', formattedResponseRate ?? 'non disponibile'],
              ].map(([label, value]) => (
                <div key={label} style={{ border: '0.5px solid var(--ng-gray-200)', borderRadius: 10, padding: 12, background: 'var(--ng-gray-50)' }}>
                  <dt style={{ fontSize: 11, color: 'var(--ng-gray-400)' }}>{label}</dt>
                  <dd className="ng-mono" style={{ marginTop: 5, fontSize: 17, fontWeight: 600, color: 'var(--ng-gray-900)' }}>{value}</dd>
                </div>
              ))}
            </dl>
          )}
          <div className="mt-4 rounded-lg border border-[#D3D1C7] bg-[#F7F7F5] p-3 text-xs text-[#444441]">
            {whatsAppCapability?.status === 'ready' ? (
              <p><strong>Canale WhatsApp pronto.</strong> Ogni invio resta subordinato ai quattro gate di consenso.</p>
            ) : whatsAppCapability?.status === 'disabled' ? (
              <p><strong>Canale WhatsApp implementato ma disabilitato.</strong> Nessun messaggio può partire finché provider, DPIA e consensi non sono pronti.</p>
            ) : whatsAppCapability ? (
              <p><strong>Canale WhatsApp non operativo.</strong> Configurazione provider incompleta o riservata ai test.</p>
            ) : (
              <p><strong>Stato WhatsApp non disponibile.</strong> Nessun invio viene abilitato in assenza del contratto BFF.</p>
            )}
            <p className="mt-2 text-[#5F5E5A]">Gate: trattamento, art. 9, consenso genitoriale se minore e opt-in WhatsApp. Nessun telefono è esposto alla piattaforma.</p>
          </div>
        </section>

        <section style={{ display: 'grid', gridTemplateColumns: 'minmax(0, 1fr) 360px', gap: 16 }}>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: 14 }}>
            {questionnaires.map((q, index) => {
              const accent = accentByQuestionnaire[q.name] || ['#EF9F27', '#3B6D11', '#534AB7', '#185FA5'][index % 4]
              const statsDomande = q.questions.length
              return (
                <button
                  key={q.id}
                  type="button"
                  onClick={() => setSelected(q)}
                  className="ng-questionnaire-card"
                  style={{
                    textAlign: 'left',
                    background: '#fff',
                    border: '0.5px solid var(--ng-gray-200)',
                    borderTop: `2px solid ${accent}`,
                    borderRadius: 12,
                    padding: 16,
                    cursor: 'pointer',
                  }}
                >
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 12 }}>
                    <div style={{ fontSize: 13, fontWeight: 600, color: 'var(--ng-gray-900)' }}>{q.name}</div>
                    <span className={q.is_active ? 'ng-badge-optimal' : 'ng-badge-caution'}>{q.is_active ? 'ATTIVO' : 'INATTIVO'}</span>
                  </div>
                  <p style={{ margin: '8px 0 10px', fontSize: 11, color: 'var(--ng-gray-400)', lineHeight: 1.45 }}>
                    {q.code === 'daily_wellness'
                      ? 'Check-in quotidiano. I valori grezzi restano invariati; il reverse è applicato solo nello scoring.'
                      : 'Intensità percepita post-sessione su scala numerica 0–10 con formulazione originale NextGoal.'}
                  </p>
                  <div style={{ display: 'grid', gap: 4, fontSize: 11, color: 'var(--ng-gray-600)' }}>
                    <div><span className="ng-mono">{statsDomande}</span> domande</div>
                    <div>versione <span className="ng-mono">{q.version}</span> · codice <span className="ng-mono">{q.code}</span></div>
                  </div>
                  <p style={{ marginTop: 12, fontSize: 11, color: 'var(--ng-gray-500)' }}>
                    Invio disponibile solo dal flusso individuale con consenso verificato.
                  </p>
                </button>
              )
            })}
          </div>

          <aside className="ng-card" style={{ padding: 16 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 14 }}>
              <div
                style={{
                  width: 36,
                  height: 36,
                  borderRadius: 8,
                  background: 'var(--ng-green-50)',
                  color: 'var(--ng-green-600)',
                  display: 'inline-flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                }}
              >
                <ClipboardList size={18} />
              </div>
              <div>
                <div style={{ fontSize: 13, fontWeight: 600, color: 'var(--ng-gray-900)' }}>{selected?.name || 'Dettaglio domande'}</div>
                <div style={{ fontSize: 11, color: 'var(--ng-gray-400)' }}>Lista domande e tipo input</div>
              </div>
            </div>
            <div style={{ display: 'grid', gap: 10 }}>
                  {(selected?.questions || []).map((item, index) => (
                <div key={item.code} style={{ padding: '10px 12px', borderRadius: 10, background: 'var(--ng-gray-50)', border: '0.5px solid var(--ng-gray-200)' }}>
                  <div style={{ fontSize: 11, color: 'var(--ng-gray-400)' }}>#{index + 1} · {inputTypeLabel(item.scale)}</div>
                  <div style={{ marginTop: 4, fontSize: 13, color: 'var(--ng-gray-900)' }}>{item.text}</div>
                  <div style={{ marginTop: 4, fontSize: 11, color: 'var(--ng-gray-500)' }}>
                    <span className="ng-mono">{item.code}</span>
                    {item.reverse_scored ? ' · reverse solo nello scoring' : ''}
                  </div>
                </div>
              ))}
            </div>
          </aside>
        </section>
        </>
      )}
    </div>
  )
}
