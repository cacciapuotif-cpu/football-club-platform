'use client'

import Link from 'next/link'
import type { HeatmapCell } from '@/types/wellness'
import InfoTooltip from '@/components/common/InfoTooltip'

type Props = {
  cells: HeatmapCell[]
  loading?: boolean
  emptyMessage?: string
}

const severityColor: Record<string, string> = {
  low: 'bg-[#EAF3DE] text-[#27500A] border-[#CFE1BA]',
  medium: 'bg-[#FAEEDA] text-[#633806] border-[#F0D7A5]',
  high: 'bg-[#FAEEDA] text-[#854F0B] border-[#EF9F27]',
  critical: 'bg-[#FCEBEB] text-[#791F1F] border-[#F7C1C1]',
}

export function HeatmapGrid({ cells, loading = false, emptyMessage = 'Nessun atleta disponibile.' }: Props) {
  if (loading) {
    return (
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        {Array.from({ length: 6 }).map((_, index) => (
          <div key={index} className="animate-pulse rounded-xl border border-[#D3D1C7] bg-white p-4">
            <div className="h-4 w-1/2 rounded bg-[#D3D1C7]" />
            <div className="mt-3 h-8 rounded bg-[#F1EFE8]" />
            <div className="mt-4 flex gap-2">
              <div className="h-6 w-16 rounded bg-[#F1EFE8]" />
              <div className="h-6 w-12 rounded bg-[#F1EFE8]" />
            </div>
          </div>
        ))}
      </div>
    )
  }

  if (!cells.length) {
    return (
      <div className="rounded-xl border border-dashed border-[#D3D1C7] bg-white p-8 text-center text-[#888780]">
        {emptyMessage}
      </div>
    )
  }

  return (
    <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
      {cells.map((cell) => {
        const severityClass =
          (cell.risk_severity && severityColor[cell.risk_severity]) || 'border-[#C8DDF4] bg-[#E6F1FB] text-[#0C447C]'
        return (
          <div
            key={cell.athlete_id}
            className={`flex flex-col rounded-xl border ${severityClass} p-4 shadow-sm transition hover:-translate-y-1`}
          >
            <div className="flex items-start justify-between">
              <div>
                <p className="text-sm font-semibold">
                  {cell.full_name ?? `Athlete ${cell.athlete_id.slice(0, 6)}`}
                </p>
                {cell.role && <p className="text-xs uppercase text-[#888780]">{cell.role}</p>}
              </div>
              <div className="flex items-center gap-1">
                <span className="text-xs font-semibold uppercase">{cell.risk_severity ?? 'n/a'}</span>
                {cell.risk_severity && (
                  <InfoTooltip
                    content={
                      <div>
                        <p className="mb-2 font-semibold">Livello di Rischio</p>
                        <ul className="space-y-1 text-xs">
                          <li><strong className="text-[#27500A]">LOW:</strong> Rischio basso, atleta in buone condizioni</li>
                          <li><strong className="text-[#633806]">MEDIUM:</strong> Rischio medio, monitorare attentamente</li>
                          <li><strong className="text-[#854F0B]">HIGH:</strong> Rischio alto, considerare riduzione del carico</li>
                          <li><strong className="text-[#791F1F]">CRITICAL:</strong> Rischio critico, richiede intervento immediato</li>
                        </ul>
                      </div>
                    }
                    position="left"
                    size="sm"
                  />
                )}
              </div>
            </div>

            <div className="mt-4 flex items-center justify-between">
              <div>
                <div className="flex items-center gap-1">
                  <p className="text-xs text-[#5F5E5A]">Readiness</p>
                  <InfoTooltip
                    content="Il punteggio di Readiness indica quanto è pronto l&apos;atleta (0-100). È calcolato combinando sonno, fatica, stress, umore e recupero muscolare. Più alto è il punteggio, più l&apos;atleta è pronto per l&apos;allenamento o la partita."
                    position="top"
                    size="sm"
                  />
                </div>
                <p className="font-mono text-xl font-bold text-[#1A1917]">
                  {cell.readiness_score !== undefined && cell.readiness_score !== null
                    ? Math.round(cell.readiness_score)
                    : '—'}
                </p>
              </div>
              <div className="text-right text-xs text-[#5F5E5A]">
                <div className="flex items-center justify-end gap-1">
                  <p>
                    Δ{' '}
                    {cell.readiness_delta !== undefined && cell.readiness_delta !== null
                      ? cell.readiness_delta > 0
                        ? `+${cell.readiness_delta.toFixed(1)}`
                        : cell.readiness_delta.toFixed(1)
                      : '—'}
                  </p>
                  <InfoTooltip
                    content="La variazione (Δ) mostra la differenza del punteggio di readiness rispetto al giorno precedente. Un valore positivo indica un miglioramento, negativo un peggioramento. Utile per monitorare le tendenze nel tempo."
                    position="top"
                    size="sm"
                  />
                </div>
                <div className="flex items-center justify-end gap-1">
                  <p>⚠️ {cell.alerts_count}</p>
                  <InfoTooltip
                    content="Il numero di alert attivi per questo atleta. Gli alert vengono generati automaticamente quando i dati di wellness superano le soglie definite nelle policy. Clicca sulla card per vedere i dettagli degli alert."
                    position="top"
                    size="sm"
                  />
                </div>
              </div>
            </div>

            <div className="mt-4 border-t border-white/40 pt-3">
              <Link
                href={`/players/${cell.athlete_id}`}
                className="text-xs font-semibold text-[#27500A] hover:text-[#3B6D11]"
              >
                Apri Athlete 360 →
              </Link>
            </div>
          </div>
        )
      })}
    </div>
  )
}
