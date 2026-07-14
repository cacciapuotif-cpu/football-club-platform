'use client'

interface MLPredictiveGuideModalProps {
  open: boolean
  onClose: () => void
}

export default function MLPredictiveGuideModal({ open, onClose }: MLPredictiveGuideModalProps) {
  if (!open) {
    return null
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center px-4 py-8">
      <div className="absolute inset-0 bg-black/40" onClick={onClose} aria-hidden="true" />

      <div className="relative w-full max-w-3xl rounded-2xl bg-white p-6 shadow-2xl">
        <div className="flex items-start justify-between gap-4">
          <div>
            <h2 className="text-2xl font-semibold text-gray-900">Guida al ML Predittivo</h2>
            <p className="mt-1 text-sm text-gray-500">
              Comprendi le analisi predittive basate su Machine Learning per progressi e rischi infortuni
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
          <section className="rounded-xl border border-gray-200 bg-gradient-to-r from-blue-50 to-purple-50 p-4 border-l-4 border-l-blue-500">
            <h3 className="font-semibold text-gray-900">1. Model Info</h3>
            <p className="mt-2 text-sm text-gray-700">
              Visualizza framework (PyTorch/Scikit-learn), versione modello, data di training e metriche
              di accuratezza. Assicurati che il modello sia aggiornato eseguendo periodicamente il training.
            </p>
          </section>

          <section className="rounded-xl border border-gray-200 bg-blue-50/60 p-4">
            <h3 className="font-semibold text-blue-900">2. Progress Score (30/60/90 giorni)</h3>
            <p className="mt-2 text-sm text-blue-900">
              Il punteggio di progresso tecnico-tattico viene calcolato su finestre di 30, 60 e 90 giorni.
              Più è alto, maggiore è il miglioramento dell&apos;atleta nel periodo considerato.
            </p>
            <ul className="mt-2 list-disc space-y-1 pl-5 text-xs text-blue-800">
              <li><strong>Trend Up (📈):</strong> Atleta in fase di crescita</li>
              <li><strong>Trend Stable (➡️):</strong> Performance stabile</li>
              <li><strong>Trend Down (📉):</strong> Possibile calo di forma, monitorare</li>
            </ul>
          </section>

          <section className="rounded-xl border border-gray-200 bg-red-50/60 p-4">
            <h3 className="font-semibold text-red-900">3. Monitoraggio Rischio (euristico)</h3>
            <p className="mt-2 text-sm text-red-900">
              Il sistema segnala situazioni di attenzione con regole trasparenti (ACWR, simmetria
              PlayerMaker, picchi di carico, wellness). Non è una predizione ML di infortunio:
              il modello predittivo verrà attivato quando saranno registrati abbastanza eventi
              infortunio reali.
            </p>
            <ul className="mt-2 list-disc space-y-1 pl-5 text-xs text-red-800">
              <li><strong>Ok (score &lt;15):</strong> Nessun segnale di attenzione</li>
              <li><strong>Attenzione (15-39):</strong> Almeno una regola attivata, monitorare</li>
              <li><strong>Alto (&ge;40):</strong> Più segnali concordanti, valutare riduzione carico</li>
            </ul>
          </section>

          <section className="rounded-xl border border-gray-200 bg-purple-50/60 p-4">
            <h3 className="font-semibold text-purple-900">4. Explainability</h3>
            <p className="mt-2 text-sm text-purple-900">
              Le feature importance mostrano quali fattori influenzano maggiormente le predizioni:
              sleep quality, stress, fatigue, training consistency. Usa queste info per interventi mirati.
            </p>
          </section>

          <section className="rounded-xl border border-gray-200 bg-emerald-50/60 p-4">
            <h3 className="font-semibold text-emerald-900">5. Radar Chart</h3>
            <p className="mt-2 text-sm text-emerald-900">
              Il grafico radar offre una visione multidimensionale dell&apos;atleta, evidenziando punti di forza
              e aree di miglioramento su diverse dimensioni (sonno, stress, fatica, consistenza allenamento).
            </p>
          </section>

          <section className="rounded-xl border border-dashed border-gray-300 p-4">
            <h3 className="font-semibold text-gray-900">Suggerimenti rapidi</h3>
            <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-gray-700">
              <li>Seleziona un giocatore dal dropdown per visualizzare le predizioni</li>
              <li>Confronta le finestre temporali per capire se il progresso è sostenibile</li>
              <li>Monitora injury risk settimanalmente per prevenire infortuni</li>
              <li>Usa explainability per personalizzare piani di allenamento e recupero</li>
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
            className="rounded-lg bg-gradient-to-r from-blue-600 to-purple-600 px-4 py-2 text-sm font-semibold text-white hover:from-blue-700 hover:to-purple-700 focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            Ho capito
          </button>
        </div>
      </div>
    </div>
  )
}
