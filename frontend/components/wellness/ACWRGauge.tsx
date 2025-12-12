'use client'

import { useMemo } from 'react'

interface ACWRGaugeProps {
  value: number | null
  status: 'optimal' | 'caution' | 'danger' | 'unknown'
  playerName?: string
  showRecommendation?: boolean
  showTrend?: boolean
  trend?: 'increasing' | 'decreasing' | 'stable' | null
  size?: 'sm' | 'md' | 'lg'
}

export default function ACWRGauge({
  value,
  status,
  playerName,
  showRecommendation = true,
  showTrend = false,
  trend,
  size = 'md'
}: ACWRGaugeProps) {
  // ACWR thresholds
  const OPTIMAL_LOW = 0.8
  const OPTIMAL_HIGH = 1.3
  const DANGER_LOW = 0.5
  const DANGER_HIGH = 1.5

  // Size configurations
  const sizeConfig = {
    sm: {
      height: 'h-32',
      valueText: 'text-3xl',
      labelText: 'text-xs',
      emojiSize: 'text-2xl'
    },
    md: {
      height: 'h-48',
      valueText: 'text-5xl',
      labelText: 'text-sm',
      emojiSize: 'text-4xl'
    },
    lg: {
      height: 'h-64',
      valueText: 'text-6xl',
      labelText: 'text-base',
      emojiSize: 'text-5xl'
    }
  }

  const config = sizeConfig[size]

  // Status configuration
  const statusConfig = useMemo(() => {
    const configs = {
      optimal: {
        color: 'text-green-600',
        bg: 'bg-green-50',
        border: 'border-green-300',
        gradient: 'from-green-400 to-green-600',
        label: 'Ottimale',
        emoji: '✅',
        recommendation: 'Carico di lavoro bilanciato. Continua con il programma attuale!'
      },
      caution: {
        color: 'text-yellow-600',
        bg: 'bg-yellow-50',
        border: 'border-yellow-300',
        gradient: 'from-yellow-400 to-yellow-600',
        label: 'Attenzione',
        emoji: '⚠️',
        recommendation: value && value < OPTIMAL_LOW
          ? 'Carico sotto-ottimale. Considera un incremento graduale del 10-15%.'
          : 'Carico elevato. Monitora attentamente i segnali di fatica.'
      },
      danger: {
        color: 'text-red-600',
        bg: 'bg-red-50',
        border: 'border-red-300',
        gradient: 'from-red-400 to-red-600',
        label: 'Rischio',
        emoji: '🔴',
        recommendation: value && value < DANGER_LOW
          ? 'Carico troppo basso! Rischio decondizionamento.'
          : 'Carico eccessivo! Riduci intensità per 3-5 giorni.'
      },
      unknown: {
        color: 'text-gray-600',
        bg: 'bg-gray-50',
        border: 'border-gray-300',
        gradient: 'from-gray-400 to-gray-600',
        label: 'N/D',
        emoji: '❓',
        recommendation: 'Dati insufficienti. Servono almeno 28 giorni di dati continuativi.'
      }
    }
    return configs[status]
  }, [status, value, OPTIMAL_LOW, DANGER_LOW])

  // Calculate gauge position (0.5 to 1.8 range visualized)
  const minVal = 0.5
  const maxVal = 1.8
  const clampedValue = value ? Math.max(minVal, Math.min(maxVal, value)) : null
  const percentage = clampedValue ? ((clampedValue - minVal) / (maxVal - minVal)) * 100 : 50

  // Trend icons
  const trendConfig = {
    increasing: { icon: '📈', label: 'In aumento', color: 'text-orange-500' },
    decreasing: { icon: '📉', label: 'In calo', color: 'text-blue-500' },
    stable: { icon: '➡️', label: 'Stabile', color: 'text-gray-500' }
  }

  if (value === null || status === 'unknown') {
    return (
      <div className={`rounded-xl border-2 p-6 ${config.height} flex items-center justify-center ${statusConfig.bg} ${statusConfig.border}`}>
        <div className="text-center">
          <div className={`${config.emojiSize} mb-2`}>{statusConfig.emoji}</div>
          <p className="text-sm text-gray-600 font-medium">{statusConfig.recommendation}</p>
        </div>
      </div>
    )
  }

  return (
    <div className={`rounded-xl border-2 p-6 ${statusConfig.bg} ${statusConfig.border}`}>
      {/* Header */}
      <div className="flex items-start justify-between mb-4">
        <div>
          <p className={`${config.labelText} text-gray-600 font-medium mb-1`}>
            ACWR {playerName && `- ${playerName}`}
          </p>
          <div className="flex items-baseline gap-3">
            <p className={`${config.valueText} font-bold ${statusConfig.color}`}>
              {value.toFixed(2)}
            </p>
            {showTrend && trend && trendConfig[trend] && (
              <div className={`flex items-center gap-1 ${trendConfig[trend].color} ${config.labelText}`}>
                <span>{trendConfig[trend].icon}</span>
                <span>{trendConfig[trend].label}</span>
              </div>
            )}
          </div>
        </div>
        <div className="text-right">
          <span className={config.emojiSize}>{statusConfig.emoji}</span>
          <p className={`${config.labelText} font-semibold ${statusConfig.color} mt-1`}>
            {statusConfig.label}
          </p>
        </div>
      </div>

      {/* Visual Gauge */}
      <div className="relative mb-3">
        {/* Background gradient bar */}
        <div className="h-4 bg-gradient-to-r from-red-400 via-yellow-300 via-30% via-green-400 via-50% via-70% via-yellow-300 to-red-400 rounded-full overflow-hidden shadow-inner">
          {/* Zone markers */}
          <div className="absolute top-0 left-[23%] w-0.5 h-4 bg-white/50" /> {/* 0.8 */}
          <div className="absolute top-0 left-[62%] w-0.5 h-4 bg-white/50" /> {/* 1.3 */}
        </div>

        {/* Current value indicator */}
        <div
          className="absolute top-1/2 -translate-y-1/2 w-5 h-5 bg-white border-3 border-gray-800 rounded-full shadow-lg transition-all duration-300"
          style={{ left: `calc(${percentage}% - 10px)` }}
        >
          <div className={`absolute inset-0.5 rounded-full bg-gradient-to-br ${statusConfig.gradient}`} />
        </div>
      </div>

      {/* Scale labels */}
      <div className="flex justify-between text-xs text-gray-500 mb-4">
        <span className="font-medium">0.5</span>
        <span className="text-green-600 font-semibold">0.8 - 1.3 Ottimale</span>
        <span className="font-medium">1.8</span>
      </div>

      {/* Recommendation */}
      {showRecommendation && (
        <div className={`p-3 rounded-lg ${statusConfig.bg} border ${statusConfig.border}`}>
          <div className="flex items-start gap-2">
            <span className="text-lg">💡</span>
            <p className={`${config.labelText} ${statusConfig.color} font-medium flex-1`}>
              {statusConfig.recommendation}
            </p>
          </div>
        </div>
      )}

      {/* Info footer */}
      <div className="mt-4 pt-3 border-t border-gray-200">
        <div className="flex justify-between items-center text-xs text-gray-500">
          <span>Acute:Chronic Workload Ratio</span>
          <span className="font-mono">{new Date().toLocaleDateString('it-IT')}</span>
        </div>
      </div>

      <style jsx>{`
        .border-3 {
          border-width: 3px;
        }
      `}</style>
    </div>
  )
}


// Export helper function to determine status from value
export function calculateACWRStatus(acwr: number | null): 'optimal' | 'caution' | 'danger' | 'unknown' {
  if (acwr === null) return 'unknown'

  const OPTIMAL_LOW = 0.8
  const OPTIMAL_HIGH = 1.3
  const DANGER_LOW = 0.5
  const DANGER_HIGH = 1.5

  if (acwr >= OPTIMAL_LOW && acwr <= OPTIMAL_HIGH) {
    return 'optimal'
  } else if (acwr < DANGER_LOW || acwr > DANGER_HIGH) {
    return 'danger'
  } else {
    return 'caution'
  }
}
