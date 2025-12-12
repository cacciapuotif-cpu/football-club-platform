'use client'

interface QuestionnairesGuideModalProps {
  open: boolean
  onClose: () => void
}

export default function QuestionnairesGuideModal({ open, onClose }: QuestionnairesGuideModalProps) {
  if (!open) {
    return null
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center px-4 py-8">
      <div className="absolute inset-0 bg-black/40" onClick={onClose} aria-hidden="true" />

      <div className="relative w-full max-w-3xl rounded-2xl bg-white p-6 shadow-2xl">
        <div className="flex items-start justify-between gap-4">
          <div>
            <h2 className="text-2xl font-semibold text-gray-900">Guida ai Questionari</h2>
            <p className="mt-1 text-sm text-gray-500">
              Crea, distribuisci e analizza questionari per raccogliere dati dagli atleti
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
            <h3 className="font-semibold text-blue-900">1. Creazione Questionari</h3>
            <p className="mt-2 text-sm text-blue-900">
              Crea questionari personalizzati con domande a scelta multipla, scala Likert, testo libero.
              Definisci aree tematiche (wellness, psicologia, lifestyle) e logica condizionale per domande dinamiche.
            </p>
            <ul className="mt-2 list-disc space-y-1 pl-5 text-xs text-blue-800">
              <li>Domande di vari tipi: scale, scelta multipla, testo</li>
              <li>Logica condizionale: mostra domande in base a risposte precedenti</li>
              <li>Template predefiniti per questionari standard</li>
            </ul>
          </section>

          <section className="rounded-xl border border-gray-200 bg-green-50/60 p-4">
            <h3 className="font-semibold text-green-900">2. Distribuzione</h3>
            <p className="mt-2 text-sm text-green-900">
              Genera link pubblici sicuri con scadenza personalizzabile (es. 30 giorni). I giocatori possono
              compilare i questionari da smartphone senza necessità di login o app dedicate.
            </p>
            <p className="mt-2 text-xs text-green-800">
              <strong>Sicurezza:</strong> I link hanno token univoci e scadono automaticamente
            </p>
          </section>

          <section className="rounded-xl border border-gray-200 bg-purple-50/60 p-4">
            <h3 className="font-semibold text-purple-900">3. Stato Attivo/Inattivo</h3>
            <p className="mt-2 text-sm text-purple-900">
              Attiva o disattiva i questionari per controllare quali sono disponibili per la compilazione.
              I questionari inattivi non possono essere compilati ma restano visualizzabili nello storico.
            </p>
          </section>

          <section className="rounded-xl border border-gray-200 bg-orange-50/60 p-4">
            <h3 className="font-semibold text-orange-900">4. Analisi Risposte</h3>
            <p className="mt-2 text-sm text-orange-900">
              Visualizza risposte aggregate, medie per domanda, distribuzioni di frequenza. Identifica pattern
              di gruppo (es. stress elevato in settimana tipo) e individua atleti con risposte critiche.
            </p>
            <ul className="mt-2 list-disc space-y-1 pl-5 text-xs text-orange-800">
              <li>Dashboard aggregati per questionario</li>
              <li>Export CSV per analisi esterne</li>
              <li>Alert automatici su risposte critiche</li>
            </ul>
          </section>

          <section className="rounded-xl border border-gray-200 bg-pink-50/60 p-4">
            <h3 className="font-semibold text-pink-900">5. Aree Tematiche</h3>
            <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-pink-900">
              <li><strong>Wellness:</strong> Sonno, alimentazione, recupero</li>
              <li><strong>Psicologia:</strong> Motivazione, ansia, stato d&apos;animo</li>
              <li><strong>Lifestyle:</strong> Abitudini, vita sociale, bilanciamento</li>
              <li><strong>Performance:</strong> Auto-valutazione tecnica e tattica</li>
            </ul>
          </section>

          <section className="rounded-xl border border-dashed border-gray-300 p-4">
            <h3 className="font-semibold text-gray-900">Suggerimenti rapidi</h3>
            <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-gray-700">
              <li>Invia questionari settimanali per monitoraggio continuo</li>
              <li>Usa link con scadenza breve (24-48h) per raccolta pre-partita</li>
              <li>Crea template riutilizzabili per questionari ricorrenti</li>
              <li>Analizza trend longitudinali per individuare pattern di squadra</li>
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
