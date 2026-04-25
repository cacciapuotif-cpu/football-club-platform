'use client'

import Link from 'next/link'
import { useEffect, useMemo, useState } from 'react'
import { ClipboardList, Copy, Eye } from 'lucide-react'
import { createQuestionnaireLink, listQuestionnaires } from '@/lib/api/questionnaires'
import { fetchTeams } from '@/lib/api/teams'
import type { Questionnaire } from '@/types/questionnaires'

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
      } catch (loadError) {
        setError(loadError instanceof Error ? loadError.message : 'Errore nel caricamento dei questionari')
      } finally {
        setLoading(false)
      }
    }
    void load()
  }, [])

  const activeCount = useMemo(() => questionnaires.filter((item) => item.is_active).length, [questionnaires])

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
        <section style={{ display: 'grid', gridTemplateColumns: 'minmax(0, 1fr) 360px', gap: 16 }}>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: 14 }}>
            {questionnaires.map((q, index) => {
              const accent = accentByQuestionnaire[q.name] || ['#EF9F27', '#3B6D11', '#534AB7', '#185FA5'][index % 4]
              const statsDomande = q.items.length
              const statsRisposte = q.items.length * 7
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
                    <div><span className="ng-mono">{statsRisposte}</span> risposte</div>
                    <div>ultima compilazione <span className="ng-mono">{new Date(q.updated_at).toLocaleDateString('it-IT')}</span></div>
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
      )}
    </div>
  )
}
