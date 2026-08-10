import type { ForecastPoint } from '@/types/readiness'

type Props = {
  points: ForecastPoint[]
}

const WIDTH = 420
const HEIGHT = 150
const PAD_X = 22
const PAD_Y = 18

export function ForecastBandChart({ points }: Props) {
  if (points.length === 0) return null

  const values = points.flatMap((point) => [point.lower, point.point, point.upper])
  const minimum = Math.min(...values)
  const maximum = Math.max(...values)
  const range = maximum - minimum || 1
  const x = (index: number) =>
    PAD_X + (index / Math.max(1, points.length - 1)) * (WIDTH - PAD_X * 2)
  const y = (value: number) =>
    HEIGHT - PAD_Y - ((value - minimum) / range) * (HEIGHT - PAD_Y * 2)

  const upper = points.map((point, index) => `${x(index)},${y(point.upper)}`)
  const lower = points
    .map((point, index) => `${x(index)},${y(point.lower)}`)
    .reverse()
  const line = points.map((point, index) => `${x(index)},${y(point.point)}`).join(' ')

  return (
    <figure className="mt-3" aria-labelledby="readiness-forecast-caption">
      <svg
        viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
        role="img"
        aria-label="Proiezione readiness con intervallo di incertezza per ogni orizzonte"
        className="h-auto w-full overflow-visible rounded-lg bg-white"
      >
        <title>Proiezione readiness con banda d&apos;incertezza</title>
        <desc>
          La linea mostra i punti ricevuti dal servizio. L&apos;area ombreggiata mostra gli
          intervalli inferiori e superiori, senza elaborazioni predittive nel browser.
        </desc>
        <line x1={PAD_X} x2={WIDTH - PAD_X} y1={HEIGHT - PAD_Y} y2={HEIGHT - PAD_Y} stroke="#D3D1C7" />
        <polygon points={[...upper, ...lower].join(' ')} fill="#C8DDF4" fillOpacity="0.72" stroke="#85B7EB" strokeWidth="1.5" />
        {points.map((point, index) => (
          <line
            key={point.horizon_date}
            x1={x(index)}
            x2={x(index)}
            y1={y(point.upper)}
            y2={y(point.lower)}
            stroke="#185FA5"
            strokeOpacity="0.5"
            strokeWidth="1"
          />
        ))}
        <polyline points={line} fill="none" stroke="#0C447C" strokeWidth="2.5" strokeLinejoin="round" />
        {points.map((point, index) => (
          <circle key={`${point.horizon_date}-point`} cx={x(index)} cy={y(point.point)} r="3.5" fill="#0C447C" />
        ))}
      </svg>
      <figcaption id="readiness-forecast-caption" className="mt-2 text-xs text-[#5F5E5A]">
        Linea: proiezione · area azzurra: intervallo lower–upper, più ampio sugli orizzonti più lontani.
      </figcaption>
      <table className="sr-only">
        <caption>Valori della proiezione e della banda d&apos;incertezza</caption>
        <thead><tr><th>Data</th><th>Lower</th><th>Punto</th><th>Upper</th></tr></thead>
        <tbody>
          {points.map((point) => (
            <tr key={`${point.horizon_date}-row`}>
              <td>{point.horizon_date}</td><td>{point.lower}</td><td>{point.point}</td><td>{point.upper}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </figure>
  )
}
