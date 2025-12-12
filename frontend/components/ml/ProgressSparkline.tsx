'use client'

import { LineChart, Line, XAxis, YAxis, ResponsiveContainer, Tooltip } from 'recharts'

interface ProgressSparklineProps {
  data: Array<{ window: string; score: number; trend: string }>
}

export default function ProgressSparkline({ data }: ProgressSparklineProps) {
  const chartData = data.map((item) => ({
    window: `${item.window}d`,
    score: item.score,
    trend: item.trend,
  }))

  return (
    <ResponsiveContainer width="100%" height={150}>
      <LineChart data={chartData}>
        <XAxis dataKey="window" />
        <YAxis domain={[0, 100]} />
        <Tooltip
          formatter={(value: number) => [`${value.toFixed(1)}`, 'Score']}
          labelFormatter={(label) => `Finestra: ${label}`}
        />
        <Line
          type="monotone"
          dataKey="score"
          stroke="#3b82f6"
          strokeWidth={2}
          dot={{ r: 4 }}
          activeDot={{ r: 6 }}
        />
      </LineChart>
    </ResponsiveContainer>
  )
}

