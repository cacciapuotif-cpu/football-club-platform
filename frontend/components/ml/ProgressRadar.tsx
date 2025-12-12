'use client'

import { Radar, RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, ResponsiveContainer } from 'recharts'

interface ProgressRadarProps {
  data: {
    sleep_quality: number
    stress: number
    fatigue: number
    training_consistency: number
  }
}

export default function ProgressRadar({ data }: ProgressRadarProps) {
  // Normalize data to 0-100 scale for radar chart
  const chartData = [
    {
      metric: 'Sonno',
      value: Math.min(100, Math.max(0, data.sleep_quality * 10)),
      fullMark: 100,
    },
    {
      metric: 'Stress',
      value: Math.min(100, Math.max(0, (10 - data.stress) * 10)), // Invert: lower stress = higher value
      fullMark: 100,
    },
    {
      metric: 'Fatica',
      value: Math.min(100, Math.max(0, (10 - data.fatigue) * 10)), // Invert: lower fatigue = higher value
      fullMark: 100,
    },
    {
      metric: 'Consistenza',
      value: Math.min(100, Math.max(0, data.training_consistency * 100)),
      fullMark: 100,
    },
  ]

  return (
    <ResponsiveContainer width="100%" height={300}>
      <RadarChart data={chartData}>
        <PolarGrid />
        <PolarAngleAxis dataKey="metric" />
        <PolarRadiusAxis angle={90} domain={[0, 100]} />
        <Radar
          name="Progresso"
          dataKey="value"
          stroke="#3b82f6"
          fill="#3b82f6"
          fillOpacity={0.6}
        />
      </RadarChart>
    </ResponsiveContainer>
  )
}

