'use client'

interface WellnessGuideModalProps {
  open: boolean
  onClose: () => void
}

export default function WellnessGuideModal({ open, onClose }: WellnessGuideModalProps) {
  if (!open) {
    return null
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center px-4 py-8">
      <div className="absolute inset-0 bg-black/40" onClick={onClose} aria-hidden="true" />

      <div className="relative w-full max-w-3xl rounded-2xl bg-white p-6 shadow-2xl">
        <div className="flex items-start justify-between gap-4">
          <div>
            <h2 className="text-2xl font-semibold text-gray-900">Guida alla Wellness Heatmap</h2>
            <p className="mt-1 text-sm text-gray-500">
              Comprendi come leggere readiness, alert e variazioni per preparare al meglio il briefing di staff.
            </p>
          </div>
          <button
            onClick={onClose}
            className="rounded-full bg-gray-100 p-2 text-gray-500 hover:text-gray-700 focus:outline-none focus:ring-2 focus:ring-blue-500"
            aria-label="Chiudi"
          >
            ✕
          </button>
        </div>

        <div className="mt-6 space-y-6">
          <section className="rounded-xl border border-gray-200 bg-blue-50/60 p-4">
            <h3 className="font-semibold text-blue-900">1. Readiness</h3>
            <p className="mt-2 text-sm text-blue-900">
              Punteggio 0-100 che combina sonno, fatica, stress, umore e recupero muscolare. Più è alto,
              più l&apos;atleta è pronto.
            </p>
          </section>

          <section className="rounded-xl border border-gray-200 bg-orange-50/60 p-4">
            <h3 className="font-semibold text-orange-900">2. Variazioni (Δ)</h3>
            <p className="mt-2 text-sm text-orange-900">
              Mostra la differenza rispetto al giorno precedente. Un valore positivo indica miglioramento,
              negativo un calo.
            </p>
          </section>

          <section className="rounded-xl border border-gray-200 bg-red-50/60 p-4">
            <h3 className="font-semibold text-red-900">3. Alert</h3>
            <p className="mt-2 text-sm text-red-900">
              Gli alert segnalano soglie superate (sonno, stress, carico, ecc.). Il numero indica quanti alert
              sono attivi per l&apos;atleta.
            </p>
          </section>

          <section className="rounded-xl border border-gray-200 bg-emerald-50/60 p-4">
            <h3 className="font-semibold text-emerald-900">4. Livello di Rischio</h3>
            <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-emerald-900">
              <li>
                <strong>LOW:</strong> atleta in condizioni ottimali
              </li>
              <li>
                <strong>MEDIUM:</strong> monitorare con attenzione
              </li>
              <li>
                <strong>HIGH:</strong> considerare riduzione del carico
              </li>
              <li>
                <strong>CRITICAL:</strong> richiede intervento immediato
              </li>
            </ul>
          </section>

          <section className="rounded-xl border border-dashed border-gray-300 p-4">
            <h3 className="font-semibold text-gray-900">Suggerimenti rapidi</h3>
            <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-gray-700">
              <li>Seleziona squadra e data per il briefing quotidiano.</li>
              <li>Clicca su &quot;Apri Athlete 360&quot; per il dettaglio di ogni atleta.</li>
              <li>Usa gli alert per pianificare scarichi, fisioterapia o check individuali.</li>
            </ul>
          </section>
        </div>

        <div className="mt-8 flex justify-end gap-3">
          <button
            onClick={onClose}
            className="rounded-lg border border-gray-300 px-4 py-2 text-sm font-semibold text-gray-700 hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            Chiudi
          </button>
          <button
            onClick={onClose}
            className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            Ho capito
          </button>
        </div>
      </div>
    </div>
  )
}

