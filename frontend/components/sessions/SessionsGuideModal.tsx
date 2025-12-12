'use client'

interface SessionsGuideModalProps {
  open: boolean
  onClose: () => void
}

export default function SessionsGuideModal({ open, onClose }: SessionsGuideModalProps) {
  if (!open) {
    return null
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center px-4 py-8">
      <div className="absolute inset-0 bg-black/40" onClick={onClose} aria-hidden="true" />

      <div className="relative w-full max-w-3xl rounded-2xl bg-white p-6 shadow-2xl">
        <div className="flex items-start justify-between gap-4">
          <div>
            <h2 className="text-2xl font-semibold text-gray-900">Guida alla Programmazione Sessioni</h2>
            <p className="mt-1 text-sm text-gray-500">
              Scopri come pianificare, visualizzare e gestire le sessioni di allenamento e partite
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
            <h3 className="font-semibold text-blue-900">1. Vista Lista e Calendario</h3>
            <p className="mt-2 text-sm text-blue-900">
              Alterna tra vista lista (dettagli completi) e calendario (pianificazione visiva) per adattare
              la visualizzazione alle tue esigenze. La vista calendario è ideale per pianificare microcicli settimanali.
            </p>
          </section>

          <section className="rounded-xl border border-gray-200 bg-green-50/60 p-4">
            <h3 className="font-semibold text-green-900">2. Filtri Avanzati</h3>
            <p className="mt-2 text-sm text-green-900">
              Filtra per squadra, tipo di sessione (allenamento, partita, recupero) e intervallo date.
              Usa i filtri per isolare le sessioni rilevanti e analizzare carichi specifici.
            </p>
          </section>

          <section className="rounded-xl border border-gray-200 bg-purple-50/60 p-4">
            <h3 className="font-semibold text-purple-900">3. Tipi di Sessione</h3>
            <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-purple-900">
              <li><strong>Training:</strong> Allenamento tecnico-tattico</li>
              <li><strong>Match:</strong> Partita ufficiale o amichevole</li>
              <li><strong>Recovery:</strong> Sessione di recupero attivo</li>
              <li><strong>Other:</strong> Sessioni speciali (test, mediche, ecc.)</li>
            </ul>
          </section>

          <section className="rounded-xl border border-gray-200 bg-orange-50/60 p-4">
            <h3 className="font-semibold text-orange-900">4. Dettagli Sessione</h3>
            <p className="mt-2 text-sm text-orange-900">
              Clicca su una sessione per vedere dettagli completi: durata, intensità, carico previsto/reale,
              note dello staff e lista giocatori partecipanti con feedback post-sessione.
            </p>
          </section>

          <section className="rounded-xl border border-dashed border-gray-300 p-4">
            <h3 className="font-semibold text-gray-900">Suggerimenti rapidi</h3>
            <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-gray-700">
              <li>Usa la vista calendario per pianificare l&apos;intera settimana di allenamenti</li>
              <li>Collega le sessioni ai dati wellness per analizzare la risposta degli atleti al carico</li>
              <li>Filtra per tipo per confrontare intensità tra allenamenti e partite</li>
              <li>Esporta i dati delle sessioni per report periodici</li>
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
