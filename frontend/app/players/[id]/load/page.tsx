'use client'

import { use } from 'react'
import Link from 'next/link'
import PlayerWeeklyLoadChart from '@/components/training/PlayerWeeklyLoadChart'
import RpeQuickAdd from '@/components/training/RpeQuickAdd'

export default function PlayerLoadPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params)

  const handleRpeSaved = () => {
    // Force chart to reload by remounting it
    // This is a simple approach - you could also use a key prop
    window.location.reload()
  }

  return (
    <div className="ng-page" style={{ maxWidth: 1200, padding: '28px 32px' }}>
      {/* Header with back link */}
      <div className="mb-6">
        <Link
          href={`/players/${id}`}
          className="inline-flex items-center mb-4"
          style={{ color: '#185FA5', textDecoration: 'none' }}
        >
          <svg
            className="w-5 h-5 mr-2"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M10 19l-7-7m0 0l7-7m-7 7h18"
            />
          </svg>
          Torna al profilo
        </Link>
        <h1 className="page-title">Carico allenamento</h1>
        <p style={{ color: '#888780', marginTop: 8, fontSize: 13 }}>Monitoraggio RPE e carico settimanale</p>
      </div>

      {/* RPE Quick Add Form */}
      <div className="mb-8">
        <RpeQuickAdd playerId={id} onSuccess={handleRpeSaved} />
      </div>

      {/* Weekly Load Chart */}
      <div className="mb-8">
        <PlayerWeeklyLoadChart playerId={id} weeks={8} />
      </div>

      {/* Info box */}
      <div className="ng-card" style={{ padding: 16, background: '#E6F1FB', borderColor: '#BFD8F3' }}>
        <h3 style={{ fontWeight: 600, color: '#0C447C', marginBottom: 8, fontSize: 13 }}>💡 Cos'è l'RPE?</h3>
        <p style={{ fontSize: 12, color: '#0C447C' }}>
          <strong>RPE (Rate of Perceived Exertion)</strong> è una scala da 0 a 10 che indica l'intensità percepita dell'allenamento dal giocatore.
        </p>
        <ul style={{ marginTop: 8, color: '#0C447C', fontSize: 12, lineHeight: 1.6, paddingLeft: 18 }}>
          <li>• <strong>0-2:</strong> Molto leggero</li>
          <li>• <strong>3-4:</strong> Leggero</li>
          <li>• <strong>5-6:</strong> Moderato</li>
          <li>• <strong>7-8:</strong> Intenso</li>
          <li>• <strong>9-10:</strong> Massimo sforzo</li>
        </ul>
        <p style={{ marginTop: 10, fontSize: 12, color: '#0C447C' }}>
          <strong>Carico sessione</strong> = RPE × Durata (minuti)
        </p>
        <p style={{ fontSize: 12, color: '#0C447C' }}>
          <strong>Carico settimanale</strong> = Somma dei carichi di tutte le sessioni della settimana
        </p>
      </div>
    </div>
  )
}
