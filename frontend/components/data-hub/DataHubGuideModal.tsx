'use client'

interface DataHubGuideModalProps {
  open: boolean
  onClose: () => void
}

export default function DataHubGuideModal({ open, onClose }: DataHubGuideModalProps) {
  if (!open) {
    return null
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center px-4 py-8">
      <div className="absolute inset-0 bg-black/40" onClick={onClose} aria-hidden="true" />

      <div className="relative w-full max-w-3xl rounded-2xl bg-white p-6 shadow-2xl">
        <div className="flex items-start justify-between gap-4">
          <div>
            <h2 className="text-2xl font-semibold text-gray-900">Guida al Data Hub</h2>
            <p className="mt-1 text-sm text-gray-500">
              Centro di gestione per import dati, questionari e integrazioni esterne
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
            <h3 className="font-semibold text-blue-900">📥 1. Import CSV</h3>
            <p className="mt-2 text-sm text-blue-900">
              Importa dati da file CSV per popolare rapidamente giocatori, sessioni, wellness e metriche.
              Il sistema riconosce automaticamente il formato e mappa le colonne ai campi del database.
            </p>
            <ul className="mt-2 list-disc space-y-1 pl-5 text-xs text-blue-800">
              <li>Importa giocatori con anagrafica completa</li>
              <li>Carica sessioni di allenamento e partite</li>
              <li>Popola dati wellness storici</li>
              <li>Importa metriche GPS e cardio</li>
            </ul>
          </section>

          <section className="rounded-xl border border-gray-200 bg-green-50/60 p-4">
            <h3 className="font-semibold text-green-900">✅ 2. Stato Import Jobs</h3>
            <p className="mt-2 text-sm text-green-900">
              Monitora in tempo reale lo stato di tutti i job di importazione: pending, running, completed, failed.
              Visualizza log dettagliati, righe elaborate e messaggi di errore per risolvere problemi.
            </p>
            <p className="mt-2 text-xs text-green-800">
              <strong>Tip:</strong> Se un job fallisce, controlla i log per vedere quali righe hanno causato errori
            </p>
          </section>

          <section className="rounded-xl border border-gray-200 bg-purple-50/60 p-4">
            <h3 className="font-semibold text-purple-900">⚡ 3. Sensori & Webhook</h3>
            <p className="mt-2 text-sm text-purple-900">
              <em>(Disponibile prossimamente)</em> Integra sensori GPS, accelerometri e webhook da sistemi
              esterni (Catapult, Polar, Garmin) per importazione automatica in tempo reale.
            </p>
          </section>

          <section className="rounded-xl border border-gray-200 bg-orange-50/60 p-4">
            <h3 className="font-semibold text-orange-900">📝 4. Questionari Giocatori</h3>
            <p className="mt-2 text-sm text-orange-900">
              Crea, gestisci e distribuisci questionari psicologici, wellness e lifestyle ai tuoi atleti.
              I giocatori possono compilarli da smartphone senza login tramite link pubblici sicuri.
            </p>
            <ul className="mt-2 list-disc space-y-1 pl-5 text-xs text-orange-800">
              <li>Crea questionari personalizzati con logica condizionale</li>
              <li>Genera link pubblici con scadenza</li>
              <li>Visualizza risposte aggregate per analisi di gruppo</li>
              <li>Esporta dati questionari in CSV</li>
            </ul>
          </section>

          <section className="rounded-xl border border-dashed border-gray-300 p-4">
            <h3 className="font-semibold text-gray-900">Suggerimenti rapidi</h3>
            <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-gray-700">
              <li>Usa CSV import per migrazioni iniziali da altri sistemi</li>
              <li>Monitora job status dopo ogni import per verificare successo</li>
              <li>Crea questionari settimanali per raccogliere feedback atleti</li>
              <li>Pianifica integrazioni webhook per automazioni future</li>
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
