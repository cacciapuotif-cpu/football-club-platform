'use client'

import { useEffect, useState } from 'react'
import {
  AlertTriangle,
  CheckCircle2,
  HelpCircle,
  DatabaseZap,
  Hourglass,
  AlertOctagon,
  TrendingDown,
  TrendingUp,
} from 'lucide-react'
import {
  getAthleteReadinessBundleCached,
  resolveAthleteIdCached,
} from '@/lib/api/readiness'
import type {
  AthleteForecast,
  AthleteReadinessBundle,
  FactorDirection,
  ReadinessFactor,
  ReadinessState,
} from '@/types/readiness'
import { ForecastBandChart } from './ForecastBandChart'

type Props = {
  athleteId?: string | null
  playerId?: string | null
  athleteName?: string
  compact?: boolean
  className?: string
}

const statePresentation: Record<ReadinessState, {
  label: string
  icon: typeof CheckCircle2
  className: string
}> = {
  green: { label: 'Readiness verde', icon: CheckCircle2, className: 'border-[#CFE1BA] bg-[#EAF3DE] text-[#27500A]' },
  amber: { label: 'Readiness ambra', icon: AlertTriangle, className: 'border-[#F0D7A5] bg-[#FAEEDA] text-[#633806]' },
  red: { label: 'Readiness rossa', icon: AlertOctagon, className: 'border-[#F7C1C1] bg-[#FCEBEB] text-[#791F1F]' },
  baseline: { label: 'Baseline in costruzione', icon: Hourglass, className: 'border-[#C8DDF4] bg-[#E6F1FB] text-[#0C447C]' },
  insufficient_data: { label: 'Dati insufficienti', icon: DatabaseZap, className: 'border-[#D3D1C7] bg-[#F1EFE8] text-[#444441]' },
}

const factorLabels: Record<string, Record<FactorDirection, string>> = {
  wellness_z: {
    below: 'Wellness sotto il suo normale',
    normal: 'Wellness in linea con il suo normale',
    above: 'Wellness sopra il suo normale',
  },
  wellness_index: {
    below: 'Wellness sotto il suo normale',
    normal: 'Wellness in linea con il suo normale',
    above: 'Wellness sopra il suo normale',
  },
  srpe_load: {
    below: 'Carico sotto il suo normale',
    normal: 'Carico in linea con il suo normale',
    above: 'Carico in aumento rispetto al suo normale',
  },
  sprint_distance: {
    below: 'Distanza sprint sotto il suo normale',
    normal: 'Distanza sprint in linea con il suo normale',
    above: 'Distanza sprint sopra il suo normale',
  },
  acwr_ewma: {
    below: 'Trend di carico sotto il suo riferimento',
    normal: 'Trend di carico in linea con il suo riferimento',
    above: 'Trend di carico sopra il suo riferimento',
  },
}

function factorLabel(factor: ReadinessFactor) {
  return factorLabels[factor.code]?.[factor.direction]
    ?? `${factor.code.replaceAll('_', ' ')} ${factor.direction === 'above' ? 'sopra' : factor.direction === 'below' ? 'sotto' : 'in linea con'} il baseline individuale`
}

function Factors({ factors, state }: { factors: ReadinessFactor[]; state: ReadinessState }) {
  let emptyReason = 'Nessun segnale è scostato dal baseline individuale.'
  if (state === 'baseline') emptyReason = 'Il baseline individuale non è ancora completo.'
  if (state === 'insufficient_data') emptyReason = 'Nessun dato sufficiente per descrivere i fattori.'

  return (
    <div>
      <div className="text-xs font-semibold uppercase tracking-wide text-[#5F5E5A]">Perché</div>
      {factors.length > 0 ? (
        <ul className="mt-2 space-y-2">
          {factors.map((factor) => {
            const DirectionIcon = factor.direction === 'above' ? TrendingUp : TrendingDown
            return (
              <li key={`${factor.code}-${factor.direction}`} className="flex items-start gap-2 text-sm text-[#1A1917]">
                <DirectionIcon aria-hidden="true" className="mt-0.5 shrink-0 text-[#5F5E5A]" size={15} />
                <span>{factorLabel(factor)}</span>
              </li>
            )
          })}
        </ul>
      ) : (
        <p className="mt-2 flex items-start gap-2 text-sm text-[#5F5E5A]">
          <HelpCircle aria-hidden="true" className="mt-0.5 shrink-0" size={15} />
          <span>{emptyReason}</span>
        </p>
      )}
    </div>
  )
}

function ObjectiveForecast({ forecast }: { forecast?: AthleteForecast }) {
  return (
    <div className="mt-4 border-t border-[#D3D1C7] pt-4 text-sm text-[#5F5E5A]">
      <div className="font-semibold text-[#1A1917]">Proiezione carico esterno</div>
      {forecast?.status === 'validated' && forecast.points.length > 0 ? (
        <ForecastBandChart points={forecast.points} />
      ) : forecast?.status === 'unvalidated' ? (
        <p className="mt-1">Proiezione carico esterno in validazione.</p>
      ) : forecast?.status === 'baseline' ? (
        <p className="mt-1">Baseline del carico esterno in costruzione.</p>
      ) : (
        <p className="mt-1">Nessun dato.</p>
      )}
      <p className="mt-2 text-xs">Nessun punto mostrato senza backtest valido e intervalli di incertezza.</p>
    </div>
  )
}

function EmptySurface({
  athleteName,
  compact,
  className = '',
  externalLoadForecast,
}: Pick<Props, 'athleteName' | 'compact' | 'className'> & { externalLoadForecast?: AthleteForecast }) {
  return (
    <article tabIndex={0} className={`rounded-xl border border-[#D3D1C7] bg-white p-4 focus:outline-none focus:ring-2 focus:ring-[#185FA5] ${className}`}>
      {athleteName ? <div className="mb-3 text-sm font-semibold text-[#1A1917]">{athleteName}</div> : null}
      <div className="inline-flex items-center gap-2 rounded-full border border-[#D3D1C7] bg-[#F1EFE8] px-3 py-2 text-sm font-semibold text-[#444441]">
        <DatabaseZap aria-hidden="true" size={17} /> Nessun dato
      </div>
      <div className="mt-4"><Factors factors={[]} state="insufficient_data" /></div>
      <div className="mt-4 border-t border-[#D3D1C7] pt-4 text-sm text-[#5F5E5A]">
        <div className="font-semibold text-[#1A1917]">Proiezione</div>
        <p className="mt-1">Nessun dato.</p>
        <p className="mt-2 text-xs">Proiezione, non predizione certa.</p>
      </div>
      <ObjectiveForecast forecast={externalLoadForecast} />
    </article>
  )
}

export function AthleteReadinessSurface({
  athleteId,
  playerId,
  athleteName,
  compact = false,
  className = '',
}: Props) {
  const [bundle, setBundle] = useState<AthleteReadinessBundle | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const controller = new AbortController()
    setLoading(true)
    setBundle(null)

    const load = async () => {
      try {
        const resolvedId = athleteId || (playerId ? await resolveAthleteIdCached(playerId) : null)
        if (!resolvedId) return
        setBundle(await getAthleteReadinessBundleCached(resolvedId))
      } catch {
        if (!controller.signal.aborted) setBundle(null)
      } finally {
        if (!controller.signal.aborted) setLoading(false)
      }
    }
    void load()
    return () => controller.abort()
  }, [athleteId, playerId])

  if (loading) {
    return (
      <article aria-busy="true" className={`animate-pulse rounded-xl border border-[#D3D1C7] bg-white p-4 ${className}`}>
        <div className="h-8 w-44 rounded-full bg-[#F1EFE8]" />
        <div className="mt-4 h-4 w-3/4 rounded bg-[#F1EFE8]" />
        {!compact ? <div className="mt-4 h-24 rounded bg-[#F8F7F4]" /> : null}
      </article>
    )
  }

  if (!bundle) return <EmptySurface athleteName={athleteName} compact={compact} className={className} />

  const { readiness, forecast, externalLoadForecast } = bundle
  if (readiness.state === 'insufficient_data') {
    return <EmptySurface athleteName={athleteName} compact={compact} className={className} externalLoadForecast={externalLoadForecast} />
  }
  const presentation = statePresentation[readiness.state]
  const StateIcon = presentation.icon
  const daysRemaining = forecast.days_remaining ?? readiness.days_remaining

  return (
    <article tabIndex={0} className={`rounded-xl border border-[#D3D1C7] bg-white p-4 shadow-sm focus:outline-none focus:ring-2 focus:ring-[#185FA5] ${className}`}>
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          {athleteName ? <div className="mb-2 text-sm font-semibold text-[#1A1917]">{athleteName}</div> : null}
          <div className={`inline-flex items-center gap-2 rounded-full border px-3 py-2 text-sm font-semibold ${presentation.className}`}>
            <StateIcon aria-hidden="true" size={17} />
            <span>{presentation.label}</span>
          </div>
        </div>
        <time className="text-xs text-[#5F5E5A]" dateTime={readiness.as_of}>Aggiornato {readiness.as_of}</time>
      </div>

      <div className="mt-4"><Factors factors={readiness.factors} state={readiness.state} /></div>

      <div className="mt-4 border-t border-[#D3D1C7] pt-4">
          <div className="text-sm font-semibold text-[#1A1917]">Proiezione</div>
          {forecast.status === 'validated' && forecast.points.length > 0 ? (
            <ForecastBandChart points={forecast.points} />
          ) : forecast.status === 'unvalidated' ? (
            <p className="mt-2 text-sm text-[#5F5E5A]">Proiezione in validazione.</p>
          ) : forecast.status === 'baseline' ? (
            <p className="mt-2 text-sm text-[#5F5E5A]">
              Sto costruendo il baseline — mancano {daysRemaining ?? '—'} giorni.
            </p>
          ) : (
            <p className="mt-2 text-sm text-[#5F5E5A]">Nessun dato.</p>
          )}
          <p className="mt-2 text-xs font-medium text-[#444441]">Proiezione, non predizione certa.</p>
      </div>
      <ObjectiveForecast forecast={externalLoadForecast} />
    </article>
  )
}
