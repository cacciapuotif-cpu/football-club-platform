import Link from 'next/link'
import {
  ArrowDown,
  ArrowUp,
  ChevronDown,
  CircleSlash2,
  Clock3,
  Minus,
} from 'lucide-react'

import type { MetricVsBaseline, VsNormal } from '@/types/baseline'

type MetricFamily = 'wellness' | 'session'

type Props = {
  family: MetricFamily
  metrics?: MetricVsBaseline[] | null
  drillDownHref?: string
  className?: string
}

const CORE_CODES = new Set([
  'wellness_index',
  'srpe_load',
  'external_load_distance',
  'sprint_distance',
  'acwr_ewma',
])

const LABELS: Record<string, string> = {
  wellness_index: 'Wellness',
  srpe_load: 'Carico interno (sRPE)',
  external_load_distance: 'Carico esterno (distanza)',
  sprint_distance: 'Sprint',
  fatigue: 'Recupero dalla fatica',
  energy: 'Energia',
  sleep: 'Sonno',
  sleep_quality: 'Qualità del sonno',
  soreness: 'Recupero muscolare',
  doms: 'Recupero muscolare',
  stress: 'Gestione dello stress',
  mood: 'Umore',
  motivation: 'Motivazione',
  hydration: 'Idratazione',
}

const UNITS: Record<string, string> = {
  wellness_index: 'pt',
  srpe_load: 'AU',
  external_load_distance: 'm',
  sprint_distance: 'm',
}

const DIRECTION: Record<
  VsNormal,
  { label: string; Icon: typeof ArrowDown; className: string }
> = {
  below: {
    label: 'Sotto il suo normale',
    Icon: ArrowDown,
    className: 'border-[#F7C1C1] bg-[#FCEBEB] text-[#791F1F]',
  },
  within: {
    label: 'Entro il suo normale',
    Icon: Minus,
    className: 'border-[#D3D1C7] bg-[#F1EFE8] text-[#444441]',
  },
  above: {
    label: 'Sopra il suo normale',
    Icon: ArrowUp,
    className: 'border-[#CFE1BA] bg-[#EAF3DE] text-[#27500A]',
  },
}

function labelFor(code: string) {
  return LABELS[code] ?? code.replaceAll('_', ' ').replace(/^./, (value) => value.toUpperCase())
}

function formatValue(metric: MetricVsBaseline, value: number) {
  const unit = UNITS[metric.code]
  const formatted = Number.isInteger(value) ? value.toString() : value.toFixed(1)
  return unit ? `${formatted} ${unit}` : formatted
}

function noDataMetric(code: string): MetricVsBaseline {
  return {
    code,
    current: null,
    baseline_mean: null,
    baseline_sd: null,
    z: null,
    vs_normal: null,
    baseline_ready: false,
  }
}

function selectMetrics(family: MetricFamily, metrics: MetricVsBaseline[]) {
  if (family === 'session') {
    const byCode = new Map(metrics.map((metric) => [metric.code, metric]))
    return [
      byCode.get('external_load_distance') ?? noDataMetric('external_load_distance'),
      byCode.get('sprint_distance') ?? noDataMetric('sprint_distance'),
    ]
  }

  const selected = metrics.filter(
    (metric) =>
      metric.code === 'wellness_index' ||
      metric.code === 'srpe_load' ||
      !CORE_CODES.has(metric.code),
  )
  if (!selected.some((metric) => metric.code === 'wellness_index')) {
    selected.unshift(noDataMetric('wellness_index'))
  }
  return selected
}

function MetricRow({
  metric,
  drillDownHref,
}: {
  metric: MetricVsBaseline
  drillDownHref?: string
}) {
  const label = labelFor(metric.code)

  if (metric.current === null) {
    return (
      <div className="rounded-lg border border-[#D3D1C7] bg-[#F8F7F4] p-3" role="status">
        <div className="text-xs font-semibold uppercase tracking-wide text-[#5F5E5A]">{label}</div>
        <div className="mt-2 flex items-center gap-2 text-sm font-medium text-[#444441]">
          <CircleSlash2 aria-hidden="true" size={16} />
          <span>Nessun dato</span>
        </div>
      </div>
    )
  }

  if (!metric.baseline_ready) {
    return (
      <div className="rounded-lg border border-[#C8DDF4] bg-[#E6F1FB] p-3" role="status">
        <div className="text-xs font-semibold uppercase tracking-wide text-[#0C447C]">{label}</div>
        <div className="mt-2 flex flex-wrap items-center gap-2 text-sm text-[#0C447C]">
          <Clock3 aria-hidden="true" size={16} />
          <span className="font-semibold">{formatValue(metric, metric.current)}</span>
          <span>· Baseline in costruzione</span>
        </div>
      </div>
    )
  }

  const direction = metric.vs_normal ? DIRECTION[metric.vs_normal] : null
  if (!direction) {
    return (
      <div className="rounded-lg border border-[#D3D1C7] bg-[#F8F7F4] p-3" role="status">
        <div className="text-xs font-semibold uppercase tracking-wide text-[#5F5E5A]">{label}</div>
        <div className="mt-2 flex items-center gap-2 text-sm font-medium text-[#444441]">
          <CircleSlash2 aria-hidden="true" size={16} />
          <span>Nessun dato</span>
        </div>
      </div>
    )
  }

  const DirectionIcon = direction.Icon
  return (
    <details className="group rounded-lg border border-[#D3D1C7] bg-white">
      <summary className="flex cursor-pointer list-none items-center justify-between gap-3 p-3 focus:outline-none focus-visible:ring-2 focus-visible:ring-[#185FA5]">
        <span>
          <span className="block text-xs font-semibold uppercase tracking-wide text-[#5F5E5A]">
            {label}
          </span>
          <span
            className={`mt-2 inline-flex items-center gap-2 rounded-full border px-2.5 py-1 text-sm font-semibold ${direction.className}`}
          >
            <DirectionIcon aria-hidden="true" size={16} />
            {direction.label}
          </span>
        </span>
        <ChevronDown aria-hidden="true" className="shrink-0 transition-transform group-open:rotate-180" size={17} />
      </summary>
      <div className="border-t border-[#D3D1C7] px-3 py-3 text-sm text-[#444441]">
        <p>
          Valore registrato:{' '}
          <strong className="font-semibold text-[#1A1917]">
            {formatValue(metric, metric.current)}
          </strong>
        </p>
        {metric.baseline_mean !== null ? (
          <p className="mt-1">
            Normale personale: {formatValue(metric, metric.baseline_mean)}
          </p>
        ) : null}
        {drillDownHref ? (
          <Link className="mt-2 inline-flex font-semibold text-[#185FA5] hover:underline" href={drillDownHref}>
            Apri il dettaglio →
          </Link>
        ) : null}
      </div>
    </details>
  )
}

export function BaselineMetricGroup({
  family,
  metrics,
  drillDownHref,
  className = '',
}: Props) {
  const selected = selectMetrics(family, metrics ?? [])

  return (
    <div className={`grid gap-2 ${className}`} data-baseline-family={family}>
      {selected.map((metric) => (
        <MetricRow key={metric.code} metric={metric} drillDownHref={drillDownHref} />
      ))}
    </div>
  )
}
