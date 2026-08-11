'use client'

import Link from 'next/link'
import { useEffect, useMemo, useState } from 'react'
import { ClipboardList, Copy, Eye, MessageCircleMore } from 'lucide-react'
import { createQuestionnaireLink, getDispatchSummary, listQuestionnaires } from '@/lib/api/questionnaires'
import { fetchTeams } from '@/lib/api/teams'
import type { DispatchSummary, Questionnaire } from '@/types/questionnaires'

interface Team {
  id: string
  name: string
}

const accentByQuestionnaire: Record<string, string> = {
  'Pre-agonistica': '#EF9F27',
  'Wellness giornaliero': '#3B6D11',
  'Psicologico POMS': '#534AB7',
  'Post-partita': '#185FA5',
}

function inputTypeLabel(value: string) {
  switch (value) {
    case 'scale_1_10':
      return 'scala 1-10'
    case 'boolean':
      return 'si/no'
    case 'text':
      return 'testo'
    default:
      return value.replaceAll('_', ' ')
  }
}

export default function QuestionnairesPage() {
  const [questionnaires, setQuestionnaires] = useState<Questionnaire[]>([])
  const [teams, setTeams] = useState<Team[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [copiedId, setCopiedId] = useState<string | null>(null)
  const [selected, setSelected] = useState<Questionnaire | null>(null)
  const [dispatchSummary, setDispatchSummary] = useState<DispatchSummary | null>(null)
  const [dispatchUnavailable, setDispatchUnavailable] = useState(false)

  useEffect(() => {
    const load = async () => {
      try {
        setLoading(true)
        const [questionnaireList, teamList] = await Promise.all([
          listQuestionnaires(),
          fetchTeams().catch(() => []),
        ])
        setQuestionnaires(questionnaireList)
        setTeams(teamList)
        setSelected(questionnaireList[0] || null)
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

  const handleCopyLink = async (questionnaireId: string) => {
    try {
      const team = teams[0]
      if (!team) {
        throw new Error('Nessuna squadra disponibile')
      }
      const expiresAt = new Date()
      expiresAt.setDate(expiresAt.getDate() + 30)
      const link = await createQuestionnaireLink({
        questionnaire_id: questionnaireId,
        team_id: team.id,
        expires_at: expiresAt.toISOString(),
      })
      await navigator.clipboard.writeText(`${window.location.origin}/q/${link.token}`)
      setCopiedId(questionnaireId)
      setTimeout(() => setCopiedId(null), 1800)
    } catch (copyError) {
      setError(copyError instanceof Error ? copyError.message : 'Errore nella generazione del link')
    }
  }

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
        <Link href="/questionnaires/new" className="ng-btn ng-btn-primary">
          + Nuovo Questionario
        </Link>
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
        </section>

        <section style={{ display: 'grid', gridTemplateColumns: 'minmax(0, 1fr) 360px', gap: 16 }}>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: 14 }}>
            {questionnaires.map((q, index) => {
              const accent = accentByQuestionnaire[q.name] || ['#EF9F27', '#3B6D11', '#534AB7', '#185FA5'][index % 4]
              const statsDomande = q.items.length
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
                    {q.description || 'Questionario pronto per distribuzione via link pubblico o somministrazione staff.'}
                  </p>
                  <div style={{ display: 'grid', gap: 4, fontSize: 11, color: 'var(--ng-gray-600)' }}>
                    <div><span className="ng-mono">{statsDomande}</span> domande</div>
                    <div>ultimo aggiornamento <span className="ng-mono">{new Date(q.updated_at).toLocaleDateString('it-IT')}</span></div>
                  </div>
                  <div style={{ display: 'flex', gap: 8, marginTop: 14, flexWrap: 'wrap' }}>
                    <Link href={`/questionnaires/${q.id}`} className="ng-btn ng-btn-primary" style={{ height: 30, padding: '0 10px', textDecoration: 'none' }}>
                      <Eye size={13} />
                      Somministra
                    </Link>
                    <button type="button" className="ng-btn" style={{ height: 30, padding: '0 10px' }} onClick={(event) => { event.preventDefault(); void handleCopyLink(q.id) }}>
                      <Copy size={13} />
                      Link pubblico
                    </button>
                    {copiedId === q.id ? <span style={{ fontSize: 11, color: 'var(--ng-green-600)', alignSelf: 'center' }}>Copiato!</span> : null}
                  </div>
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
                  {(selected?.items || []).map((item, index) => (
                <div key={item.id} style={{ padding: '10px 12px', borderRadius: 10, background: 'var(--ng-gray-50)', border: '0.5px solid var(--ng-gray-200)' }}>
                  <div style={{ fontSize: 11, color: 'var(--ng-gray-400)' }}>#{index + 1} · {inputTypeLabel(item.input_type)}</div>
                  <div style={{ marginTop: 4, fontSize: 13, color: 'var(--ng-gray-900)' }}>{item.label}</div>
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
