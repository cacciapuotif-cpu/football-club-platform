'use client'

interface VideoAnalysisGuideModalProps {
  open: boolean
  onClose: () => void
}

export default function VideoAnalysisGuideModal({ open, onClose }: VideoAnalysisGuideModalProps) {
  if (!open) {
    return null
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center px-4 py-8">
      <div className="absolute inset-0 bg-black/40" onClick={onClose} aria-hidden="true" />

      <div className="relative w-full max-w-3xl rounded-2xl bg-white p-6 shadow-2xl">
        <div className="flex items-start justify-between gap-4">
          <div>
            <h2 className="text-2xl font-semibold text-gray-900">Guida alla Video Analysis</h2>
            <p className="mt-1 text-sm text-gray-500">
              Impara a caricare, processare e analizzare video di allenamenti e partite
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
            <h3 className="font-semibold text-blue-900">📤 1. Upload & Processing</h3>
            <p className="mt-2 text-sm text-blue-900">
              Carica i video di partite e allenamenti. Il sistema li processa automaticamente estraendo
              frame, metadata e preparando il materiale per il tracking dei giocatori.
            </p>
            <p className="mt-2 text-xs text-blue-800">
              <strong>Formati supportati:</strong> MP4, AVI, MOV | <strong>Max size:</strong> 2GB per file
            </p>
          </section>

          <section className="rounded-xl border border-gray-200 bg-green-50/60 p-4">
            <h3 className="font-semibold text-green-900">📍 2. Tracking Giocatori</h3>
            <p className="mt-2 text-sm text-green-900">
              Il tracking rileva automaticamente la posizione dei giocatori frame per frame utilizzando
              algoritmi di computer vision. Puoi visualizzare traiettorie, distanze percorse e velocità.
            </p>
            <ul className="mt-2 list-disc space-y-1 pl-5 text-xs text-green-800">
              <li>Identificazione automatica dei giocatori</li>
              <li>Tracking multi-oggetto in tempo reale</li>
              <li>Esportazione coordinate X/Y per ogni frame</li>
            </ul>
          </section>

          <section className="rounded-xl border border-gray-200 bg-orange-50/60 p-4">
            <h3 className="font-semibold text-orange-900">🔥 3. Heatmap</h3>
            <p className="mt-2 text-sm text-orange-900">
              Visualizza le zone del campo più frequentate da ciascun giocatore. Le heatmap aiutano a capire
              il posizionamento tattico, la copertura degli spazi e le tendenze individuali.
            </p>
            <p className="mt-2 text-xs text-orange-800">
              <strong>Uso:</strong> Analisi tattica, confronto pre/post partita, valutazione ruoli
            </p>
          </section>

          <section className="rounded-xl border border-gray-200 bg-purple-50/60 p-4">
            <h3 className="font-semibold text-purple-900">🎬 4. Eventi & Clip</h3>
            <p className="mt-2 text-sm text-purple-900">
              Marca eventi chiave (gol, assist, tackle, passaggi chiave) e genera clip video automatiche.
              Le clip possono essere condivise con staff e giocatori per review individuali o collettive.
            </p>
            <ul className="mt-2 list-disc space-y-1 pl-5 text-xs text-purple-800">
              <li>Tagging manuale o automatico degli eventi</li>
              <li>Generazione clip da timestamp</li>
              <li>Export clip per social media o report</li>
            </ul>
          </section>

          <section className="rounded-xl border border-dashed border-gray-300 p-4">
            <h3 className="font-semibold text-gray-900">Suggerimenti rapidi</h3>
            <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-gray-700">
              <li>Carica video subito dopo partite/allenamenti per analisi immediate</li>
              <li>Usa heatmap per briefing pre-partita e debriefing post-partita</li>
              <li>Genera clip per feedback personalizzati ai giocatori</li>
              <li>Integra tracking con dati GPS per validazione incrociata</li>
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
