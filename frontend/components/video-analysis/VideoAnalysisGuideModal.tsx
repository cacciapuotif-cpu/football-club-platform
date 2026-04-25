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

      <div className="relative w-full max-w-3xl rounded-2xl border border-[#D3D1C7] bg-white p-6 shadow-2xl">
        <div className="flex items-start justify-between gap-4">
          <div>
            <h2 className="text-2xl font-semibold text-[#1A1917]">Guida alla Video Analysis</h2>
            <p className="mt-1 text-sm text-[#888780]">
              Impara a caricare, processare e analizzare video di allenamenti e partite
            </p>
          </div>
          <button
            onClick={onClose}
            className="rounded-full bg-[#F1EFE8] p-2 text-[#888780] hover:text-[#1A1917] focus:outline-none focus:ring-2 focus:ring-[#185FA5]"
            aria-label="Chiudi"
          >
            ✕
          </button>
        </div>

        <div className="mt-6 space-y-6">
          <section className="rounded-xl border border-[#C8DDF4] bg-[#E6F1FB] p-4">
            <h3 className="font-semibold text-[#0C447C]">📤 1. Upload & Processing</h3>
            <p className="mt-2 text-sm text-[#0C447C]">
              Carica i video di partite e allenamenti. Il sistema li processa automaticamente estraendo
              frame, metadata e preparando il materiale per il tracking dei giocatori.
            </p>
            <p className="mt-2 text-xs text-[#0C447C]">
              <strong>Formati supportati:</strong> MP4, AVI, MOV | <strong>Max size:</strong> 2GB per file
            </p>
          </section>

          <section className="rounded-xl border border-[#CFE1BA] bg-[#EAF3DE] p-4">
            <h3 className="font-semibold text-[#27500A]">📍 2. Tracking Giocatori</h3>
            <p className="mt-2 text-sm text-[#27500A]">
              Il tracking rileva automaticamente la posizione dei giocatori frame per frame utilizzando
              algoritmi di computer vision. Puoi visualizzare traiettorie, distanze percorse e velocità.
            </p>
            <ul className="mt-2 list-disc space-y-1 pl-5 text-xs text-[#27500A]">
              <li>Identificazione automatica dei giocatori</li>
              <li>Tracking multi-oggetto in tempo reale</li>
              <li>Esportazione coordinate X/Y per ogni frame</li>
            </ul>
          </section>

          <section className="rounded-xl border border-[#F0D7A5] bg-[#FAEEDA] p-4">
            <h3 className="font-semibold text-[#633806]">🔥 3. Heatmap</h3>
            <p className="mt-2 text-sm text-[#633806]">
              Visualizza le zone del campo più frequentate da ciascun giocatore. Le heatmap aiutano a capire
              il posizionamento tattico, la copertura degli spazi e le tendenze individuali.
            </p>
            <p className="mt-2 text-xs text-[#633806]">
              <strong>Uso:</strong> Analisi tattica, confronto pre/post partita, valutazione ruoli
            </p>
          </section>

          <section className="rounded-xl border border-[#D7D4F8] bg-[#EEEDFE] p-4">
            <h3 className="font-semibold text-[#534AB7]">🎬 4. Eventi & Clip</h3>
            <p className="mt-2 text-sm text-[#534AB7]">
              Marca eventi chiave (gol, assist, tackle, passaggi chiave) e genera clip video automatiche.
              Le clip possono essere condivise con staff e giocatori per review individuali o collettive.
            </p>
            <ul className="mt-2 list-disc space-y-1 pl-5 text-xs text-[#534AB7]">
              <li>Tagging manuale o automatico degli eventi</li>
              <li>Generazione clip da timestamp</li>
              <li>Export clip per social media o report</li>
            </ul>
          </section>

          <section className="rounded-xl border border-dashed border-[#D3D1C7] p-4">
            <h3 className="font-semibold text-[#1A1917]">Suggerimenti rapidi</h3>
            <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-[#5F5E5A]">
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
            className="rounded-lg border border-[#D3D1C7] px-4 py-2 text-sm font-semibold text-[#5F5E5A] hover:bg-[#F8F7F4] focus:outline-none focus:ring-2 focus:ring-[#185FA5]"
          >
            Chiudi
          </button>
          <button
            onClick={onClose}
            className="rounded-lg bg-[#185FA5] px-4 py-2 text-sm font-semibold text-white hover:bg-[#0C447C] focus:outline-none focus:ring-2 focus:ring-[#185FA5]"
          >
            Ho capito
          </button>
        </div>
      </div>
    </div>
  )
}
