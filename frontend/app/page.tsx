'use client'

import Link from 'next/link'
import { useEffect, useState } from 'react'
import {
  ArrowRight,
  Bell,
  CalendarDays,
  CheckCircle2,
  DatabaseZap,
  Lightbulb,
  SlidersHorizontal,
} from 'lucide-react'
import { AnchoredAssistant } from '@/components/insights/AnchoredAssistant'
import { InsightsReadinessPanel } from '@/components/insights/InsightsReadinessPanel'
import { InsightOverlayChart } from '@/components/insights/InsightOverlayChart'
import { getTodayInsights } from '@/lib/api/insights'
import { fetchTeams, type Team } from '@/lib/api/teams'
import type { TodayInsightFeed } from '@/types/insights'

export default function HomePage() {
  const [team, setTeam] = useState<Team | null>(null)
  const [feed, setFeed] = useState<TodayInsightFeed | null>(null)
  const [loading, setLoading] = useState(true)
  const [unavailable, setUnavailable] = useState(false)
  const [noAuthorizedTeam, setNoAuthorizedTeam] = useState(false)

  useEffect(() => {
    const controller = new AbortController()

    const loadFeed = async () => {
      setLoading(true)
      setUnavailable(false)
      setNoAuthorizedTeam(false)
      setFeed(null)
      try {
        const teams = await fetchTeams()
        if (controller.signal.aborted) return
        const authorizedTeam = teams[0] ?? null
        setTeam(authorizedTeam)
        if (!authorizedTeam) {
          setNoAuthorizedTeam(true)
          return
        }
        const receivedFeed = await getTodayInsights(authorizedTeam.id, controller.signal)
        if (!controller.signal.aborted) setFeed(receivedFeed)
      } catch {
        if (!controller.signal.aborted) {
          setFeed(null)
          setUnavailable(true)
        }
      } finally {
        if (!controller.signal.aborted) setLoading(false)
      }
    }

    void loadFeed()
    return () => controller.abort()
  }, [])

  const today = new Intl.DateTimeFormat('it-IT', {
    weekday: 'long',
    day: '2-digit',
    month: 'long',
  }).format(new Date())
  const objectiveCards = feed?.objective_cards ?? []
  const psychologicalCards = feed?.cards ?? []
  const hasAdmittedSignals = objectiveCards.length > 0 || psychologicalCards.length > 0

  return (
    <main className="ng-page max-w-5xl">
      <header className="mb-6 flex flex-wrap items-start justify-between gap-4">
        <div>
          <p className="section-label mb-2">Sezione unificata</p>
          <h1 className="page-title text-2xl">Insights</h1>
          <p className="mt-2 flex items-center gap-2 text-xs capitalize text-[#5F5E5A]">
            <CalendarDays aria-hidden="true" size={14} />
            {today}{team ? ' · panoramica società' : ''}
          </p>
        </div>
        <div className="inline-flex items-center gap-2 rounded-full border border-[#C8DDF4] bg-[#E6F1FB] px-3 py-2 text-xs font-semibold text-[#0C447C]">
          <Lightbulb aria-hidden="true" size={15} />
          Solo segnali oltre il gate
        </div>
      </header>

      <nav aria-label="Viste Insights" className="mb-6 flex flex-wrap gap-2">
        <a href="#feed" className="ng-btn">Da notare</a>
        <a href="#readiness" className="ng-btn">Readiness</a>
        <a href="#assistant" className="ng-btn">Assistente</a>
        <a href="#insight-tools" className="ng-btn">Strumenti</a>
      </nav>

      <section id="feed" aria-labelledby="feed-title">
        <div className="mb-4">
          <p className="section-label mb-1">Oggi</p>
          <h2 id="feed-title" className="text-xl font-semibold text-[#1A1917]">Da notare</h2>
          <p className="mt-1 text-sm text-[#5F5E5A]">Alert e consigli emergono qui solo quando superano il gate.</p>
        </div>

      {loading ? (
        <section aria-busy="true" aria-live="polite" className="space-y-3">
          <div className="h-44 animate-pulse rounded-xl border border-[#D3D1C7] bg-white" />
          <span className="sr-only">Caricamento insight di oggi</span>
        </section>
      ) : noAuthorizedTeam ? (
        <section role="status" className="rounded-xl border border-[#D3D1C7] bg-white p-6 text-center">
          <DatabaseZap aria-hidden="true" className="mx-auto text-[#5F5E5A]" size={28} />
          <h2 className="mt-3 text-base font-semibold text-[#1A1917]">Nessuna squadra autorizzata</h2>
          <p className="mt-2 text-sm text-[#5F5E5A]">Nessuna card può essere richiesta per questa vista.</p>
        </section>
      ) : unavailable ? (
        <section role="status" className="rounded-xl border border-[#D3D1C7] bg-white p-6 text-center">
          <DatabaseZap aria-hidden="true" className="mx-auto text-[#5F5E5A]" size={28} />
          <h2 className="mt-3 text-base font-semibold text-[#1A1917]">Insight non disponibili</h2>
          <p className="mt-2 text-sm text-[#5F5E5A]">Nessuna card mostrata senza una risposta valida del servizio.</p>
        </section>
      ) : feed ? (
        <div className="space-y-4">
          {hasAdmittedSignals ? (
            <section aria-label="Insight ammessi oggi" className="space-y-4">
              {objectiveCards.map((card) => (
                <Link
                  key={`objective-${card.athlete_id}-${card.metric}`}
                  href={card.drill_down_url}
                  className="group block rounded-xl border border-[#CFE1BA] bg-white p-4 no-underline shadow-sm transition hover:border-[#97C459] hover:shadow-md focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#3B6D11] sm:p-5"
                >
                  <article>
                    <div className="flex items-start justify-between gap-4">
                      <div>
                        <p className="text-xs font-semibold uppercase tracking-wide text-[#3B6D11]">Dato oggettivo · oltre il gate</p>
                        <p className="mt-1 text-sm font-semibold text-[#27500A]">{card.athlete_name}</p>
                        <p className="mt-1 text-xs text-[#5F5E5A]">{card.team_name}</p>
                        <h2 className="mt-2 text-lg font-semibold leading-snug text-[#1A1917] sm:text-xl">
                          {card.message}
                        </h2>
                      </div>
                      <ArrowRight aria-hidden="true" className="mt-1 shrink-0 text-[#3B6D11] transition group-hover:translate-x-1" size={20} />
                    </div>
                    <p className="mt-3 text-sm text-[#444441]">{card.coach_note}</p>
                    <p className="mt-2 text-xs font-medium text-[#5F5E5A]">Evidenza: {card.evidence}</p>
                  </article>
                </Link>
              ))}
              {psychologicalCards.map((card) => (
                <Link
                  key={`${card.athlete_id}-${card.headline}`}
                  href={card.drill_down_url}
                  className="group block rounded-xl border border-[#D3D1C7] bg-white p-4 no-underline shadow-sm transition hover:border-[#85B7EB] hover:shadow-md focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#185FA5] sm:p-5"
                >
                  <article>
                    <div className="flex items-start justify-between gap-4">
                      <div>
                        <p className="text-xs font-semibold uppercase tracking-wide text-[#185FA5]">Segnale psicologico · oltre il gate</p>
                        <p className="mt-1 text-sm font-semibold text-[#0C447C]">{card.athlete_name}</p>
                        <h2 className="mt-2 text-lg font-semibold leading-snug text-[#1A1917] sm:text-xl">
                          {card.headline}
                        </h2>
                      </div>
                      <ArrowRight aria-hidden="true" className="mt-1 shrink-0 text-[#185FA5] transition group-hover:translate-x-1" size={20} />
                    </div>
                    <InsightOverlayChart overlay={card.overlay} athleteName={card.athlete_name} />
                    <p className="mt-3 text-xs font-medium text-[#444441]">
                      Associazione da verificare nel dettaglio.
                    </p>
                  </article>
                </Link>
              ))}
            </section>
          ) : (
            <section role="status" className="rounded-xl border border-[#CFE1BA] bg-[#EAF3DE] p-6 text-center text-[#27500A]">
              <CheckCircle2 aria-hidden="true" className="mx-auto" size={28} />
              <h2 className="mt-3 text-base font-semibold">Nulla di rilevante oggi</h2>
              <p className="mt-2 text-sm">Nessun segnale oggettivo o psicologico ha superato il proprio gate.</p>
            </section>
          )}
          {feed.cold_start ? (
            <aside role="note" className="rounded-lg border border-[#C8DDF4] bg-[#E6F1FB] px-4 py-3 text-sm text-[#0C447C]">
              <span className="font-semibold">Baseline psicologico in costruzione</span>
              {' — '}mancano {feed.days_remaining ?? '—'} giorni. Gli insight oggettivi usano un gate separato.
            </aside>
          ) : null}
        </div>
      ) : null}
      </section>

      <div className="mt-8 space-y-8">
        <InsightsReadinessPanel />
        {team ? <AnchoredAssistant teamId={team.id} /> : null}

        <section id="insight-tools" aria-labelledby="insight-tools-title" className="rounded-xl border border-[#D3D1C7] bg-white p-5">
          <div className="flex items-start gap-3">
            <SlidersHorizontal aria-hidden="true" className="mt-0.5 text-[#5F5E5A]" size={20} />
            <div>
              <h2 id="insight-tools-title" className="text-lg font-semibold text-[#1A1917]">Strumenti operativi</h2>
              <p className="mt-1 text-sm text-[#5F5E5A]">
                Le funzioni storiche restano raggiungibili come drill-down; non generano card nella superficie primaria senza gate.
              </p>
            </div>
          </div>
          <div className="mt-4 grid gap-3 sm:grid-cols-2">
            <Link href="/alerts" className="rounded-lg border border-[#D3D1C7] p-4 no-underline hover:border-[#85B7EB]">
              <span className="flex items-center gap-2 font-semibold text-[#1A1917]"><Bell aria-hidden="true" size={17} /> Registro alert</span>
              <span className="mt-1 block text-sm text-[#5F5E5A]">Gestione e risoluzione degli alert operativi.</span>
            </Link>
            <Link href="/monitoring" className="rounded-lg border border-[#D3D1C7] p-4 no-underline hover:border-[#85B7EB]">
              <span className="flex items-center gap-2 font-semibold text-[#1A1917]"><Lightbulb aria-hidden="true" size={17} /> Consigli e confronto</span>
              <span className="mt-1 block text-sm text-[#5F5E5A]">Dettaglio progressivo per atleta e confronto squadra.</span>
            </Link>
          </div>
        </section>
      </div>
    </main>
  )
}
