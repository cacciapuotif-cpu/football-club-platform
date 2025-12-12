'use client'

interface ReportGuideModalProps {
  open: boolean
  onClose: () => void
}

export default function ReportGuideModal({ open, onClose }: ReportGuideModalProps) {
  if (!open) {
    return null
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center px-4 py-8">
      <div className="absolute inset-0 bg-black/40" onClick={onClose} aria-hidden="true" />

      <div className="relative w-full max-w-3xl rounded-2xl bg-white p-6 shadow-2xl">
        <div className="flex items-start justify-between gap-4">
          <div>
            <h2 className="text-2xl font-semibold text-gray-900">Guida ai Report Wellness</h2>
            <p className="mt-1 text-sm text-gray-500">
              Impara a leggere grafici, KPI e analisi per monitorare l&apos;andamento degli atleti
            </p>
          </div>
          <button
            onClick={onClose}
            className="rounded-full bg-gray-100 p-2 text-gray-500 hover:text-gray-700 focus:outline-none focus:ring-2 focus:ring-purple-500"
            aria-label="Chiudi"
          >
            ✕
          </button>
        </div>

        <div className="mt-6 space-y-6">
          <section className="rounded-xl border border-gray-200 bg-purple-50/60 p-4">
            <h3 className="font-semibold text-purple-900">1. Selezione Giocatore</h3>
            <p className="mt-2 text-sm text-purple-900">
              Filtra per nome o ruolo per trovare rapidamente il giocatore di interesse. Clicca su
              &quot;Visualizza Report&quot; per accedere ai grafici dettagliati e alle analisi personalizzate.
            </p>
          </section>

          <section className="rounded-xl border border-gray-200 bg-blue-50/60 p-4">
            <h3 className="font-semibold text-blue-900">2. Grafici di Tendenza</h3>
            <p className="mt-2 text-sm text-blue-900">
              I grafici mostrano l&apos;andamento nel tempo delle metriche wellness (sonno, stress, fatica,
              recupero muscolare) e performance. Puoi aggregare i dati per giorno, settimana o mese.
            </p>
          </section>

          <section className="rounded-xl border border-gray-200 bg-green-50/60 p-4">
            <h3 className="font-semibold text-green-900">3. KPI Aggregati</h3>
            <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-green-900">
              <li><strong>Min/Max:</strong> Valori estremi per identificare picchi di stress o recupero</li>
              <li><strong>Media:</strong> Baseline dell&apos;atleta per confronti longitudinali</li>
              <li><strong>Trend %:</strong> Variazione percentuale rispetto ai periodi precedenti</li>
            </ul>
          </section>

          <section className="rounded-xl border border-gray-200 bg-orange-50/60 p-4">
            <h3 className="font-semibold text-orange-900">4. Export CSV</h3>
            <p className="mt-2 text-sm text-orange-900">
              Esporta i dati analizzati in formato CSV per elaborazioni offline, condivisione con lo staff medico
              o integrazione con strumenti di analisi esterni.
            </p>
          </section>

          <section className="rounded-xl border border-gray-200 bg-pink-50/60 p-4">
            <h3 className="font-semibold text-pink-900">5. Heatmap e Video Clip (NEW)</h3>
            <p className="mt-2 text-sm text-pink-900">
              Nei report giocatore puoi ora visualizzare heatmap di posizionamento e clip video degli eventi salienti.
              Questa funzionalità integra dati performance con analisi video.
            </p>
          </section>

          <section className="rounded-xl border border-dashed border-gray-300 p-4">
            <h3 className="font-semibold text-gray-900">Suggerimenti rapidi</h3>
            <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-gray-700">
              <li>Confronta i trend wellness con le performance in partita per individuare correlazioni</li>
              <li>Usa i report settimanali per briefing di staff e decisioni mediche</li>
              <li>Monitora le variazioni % per identificare precocemente cali di forma</li>
              <li>Integra i dati video per una visione olistica dell&apos;atleta</li>
            </ul>
          </section>
        </div>

        <div className="mt-8 flex justify-end gap-3">
          <button
            onClick={onClose}
            className="rounded-lg border border-gray-300 px-4 py-2 text-sm font-semibold text-gray-700 hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-purple-500"
          >
            Chiudi
          </button>
          <button
            onClick={onClose}
            className="rounded-lg bg-purple-600 px-4 py-2 text-sm font-semibold text-white hover:bg-purple-700 focus:outline-none focus:ring-2 focus:ring-purple-500"
          >
            Ho capito
          </button>
        </div>
      </div>
    </div>
  )
}
