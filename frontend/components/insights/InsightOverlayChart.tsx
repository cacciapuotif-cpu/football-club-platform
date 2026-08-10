import type { InsightOverlay } from '@/types/insights'

type Props = {
  overlay: InsightOverlay
  athleteName: string
}

const WIDTH = 520
const HEIGHT = 170
const PAD_X = 24
const PAD_Y = 20
const SERIES_COLORS = ['#0C447C', '#854F0B'] as const

export function InsightOverlayChart({ overlay, athleteName }: Props) {
  const receivedPoints = overlay.series.flatMap((series) => series.points)
  const dates = Array.from(new Set(receivedPoints.map((point) => point.date))).sort()
  const values = receivedPoints.map((point) => point.value)
  const minimum = Math.min(0, ...values)
  const maximum = Math.max(0, ...values)
  const range = maximum - minimum || 1
  const x = (date: string) =>
    PAD_X
      + (dates.indexOf(date) / Math.max(1, dates.length - 1)) * (WIDTH - PAD_X * 2)
  const y = (value: number) =>
    HEIGHT - PAD_Y - ((value - minimum) / range) * (HEIGHT - PAD_Y * 2)

  return (
    <figure className="mt-4" aria-label={`Confronto dei segnali per ${athleteName}`}>
      <svg
        viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
        role="img"
        aria-label={`${overlay.series[0].label} e ${overlay.series[1].label}, valori ricevuti dal servizio`}
        className="h-auto w-full overflow-visible rounded-lg bg-[#F8F7F4]"
      >
        <title>{overlay.series[0].label} e {overlay.series[1].label}</title>
        <desc>
          Le due linee mostrano gli scostamenti dal baseline individuale già calcolati
          dal servizio. La linea orizzontale indica il baseline.
        </desc>
        <line
          x1={PAD_X}
          x2={WIDTH - PAD_X}
          y1={y(0)}
          y2={y(0)}
          stroke="#888780"
          strokeDasharray="4 4"
        />
        {overlay.series.map((series, seriesIndex) => (
          <g key={series.code}>
            <polyline
              points={series.points
                .map((point) => `${x(point.date)},${y(point.value)}`)
                .join(' ')}
              fill="none"
              stroke={SERIES_COLORS[seriesIndex]}
              strokeWidth="2.5"
              strokeLinejoin="round"
              strokeLinecap="round"
            />
            {series.points.map((point) => (
              <circle
                key={`${series.code}-${point.date}`}
                cx={x(point.date)}
                cy={y(point.value)}
                r="3"
                fill={SERIES_COLORS[seriesIndex]}
              />
            ))}
          </g>
        ))}
      </svg>
      <figcaption className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-[#5F5E5A]">
        {overlay.series.map((series, index) => (
          <span key={`${series.code}-legend`} className="inline-flex items-center gap-1.5">
            <span
              aria-hidden="true"
              className="h-0.5 w-4 rounded"
              style={{ backgroundColor: SERIES_COLORS[index] }}
            />
            {series.label}
          </span>
        ))}
      </figcaption>
      <table className="sr-only">
        <caption>Valori delle due serie ricevute per {athleteName}</caption>
        <thead><tr><th>Serie</th><th>Data</th><th>Scostamento dal baseline</th></tr></thead>
        <tbody>
          {overlay.series.flatMap((series) => series.points.map((point) => (
            <tr key={`${series.code}-${point.date}-row`}>
              <td>{series.label}</td><td>{point.date}</td><td>{point.value}</td>
            </tr>
          )))}
        </tbody>
      </table>
    </figure>
  )
}
