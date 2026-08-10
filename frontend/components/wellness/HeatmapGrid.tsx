'use client'

import Link from 'next/link'
import type { HeatmapCell } from '@/types/wellness'
import InfoTooltip from '@/components/common/InfoTooltip'
import { AthleteReadinessSurface } from '@/components/readiness/AthleteReadinessSurface'

type Props = {
  cells: HeatmapCell[]
  loading?: boolean
  emptyMessage?: string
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
        return (
          <div
            key={cell.athlete_id}
            className="flex flex-col rounded-xl border border-[#D3D1C7] bg-white p-4 shadow-sm"
          >
            <div className="flex items-start justify-between">
              <div>
                <p className="text-sm font-semibold">
                  {cell.full_name ?? `Athlete ${cell.athlete_id.slice(0, 6)}`}
                </p>
                {cell.role && <p className="text-xs uppercase text-[#888780]">{cell.role}</p>}
              </div>
            </div>

            <AthleteReadinessSurface athleteId={cell.athlete_id} compact className="mt-4" />

            <div className="mt-4 flex items-center justify-end">
              <div className="text-right text-xs text-[#5F5E5A]">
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
                href={`/athletes/${cell.athlete_id}`}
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
