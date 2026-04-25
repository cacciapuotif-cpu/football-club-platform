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

      <div className="relative w-full max-w-3xl rounded-2xl border border-[#D3D1C7] bg-white p-6 shadow-2xl">
        <div className="flex items-start justify-between gap-4">
          <div>
            <h2 className="text-2xl font-semibold text-[#1A1917]">Guida alla Wellness Heatmap</h2>
            <p className="mt-1 text-sm text-[#888780]">
              Comprendi come leggere readiness, alert e variazioni per preparare al meglio il briefing di staff.
            </p>
          </div>
          <button
            onClick={onClose}
            className="rounded-full bg-[#F1EFE8] p-2 text-[#888780] hover:text-[#1A1917] focus:outline-none focus:ring-2 focus:ring-[#3B6D11]"
            aria-label="Chiudi"
          >
            ✕
          </button>
        </div>

        <div className="mt-6 space-y-6">
          <section className="rounded-xl border border-[#C8DDF4] bg-[#E6F1FB] p-4">
            <h3 className="font-semibold text-[#0C447C]">1. Readiness</h3>
            <p className="mt-2 text-sm text-[#0C447C]">
              Punteggio 0-100 che combina sonno, fatica, stress, umore e recupero muscolare. Più è alto,
              più l&apos;atleta è pronto.
            </p>
          </section>

          <section className="rounded-xl border border-[#F0D7A5] bg-[#FAEEDA] p-4">
            <h3 className="font-semibold text-[#633806]">2. Variazioni (Δ)</h3>
            <p className="mt-2 text-sm text-[#633806]">
              Mostra la differenza rispetto al giorno precedente. Un valore positivo indica miglioramento,
              negativo un calo.
            </p>
          </section>

          <section className="rounded-xl border border-[#F7C1C1] bg-[#FCEBEB] p-4">
            <h3 className="font-semibold text-[#791F1F]">3. Alert</h3>
            <p className="mt-2 text-sm text-[#791F1F]">
              Gli alert segnalano soglie superate (sonno, stress, carico, ecc.). Il numero indica quanti alert
              sono attivi per l&apos;atleta.
            </p>
          </section>

          <section className="rounded-xl border border-[#CFE1BA] bg-[#EAF3DE] p-4">
            <h3 className="font-semibold text-[#27500A]">4. Livello di Rischio</h3>
            <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-[#27500A]">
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

          <section className="rounded-xl border border-dashed border-[#D3D1C7] p-4">
            <h3 className="font-semibold text-[#1A1917]">Suggerimenti rapidi</h3>
            <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-[#5F5E5A]">
              <li>Seleziona squadra e data per il briefing quotidiano.</li>
              <li>Clicca su &quot;Apri Athlete 360&quot; per il dettaglio di ogni atleta.</li>
              <li>Usa gli alert per pianificare scarichi, fisioterapia o check individuali.</li>
            </ul>
          </section>
        </div>

        <div className="mt-8 flex justify-end gap-3">
          <button
            onClick={onClose}
            className="rounded-lg border border-[#D3D1C7] px-4 py-2 text-sm font-semibold text-[#5F5E5A] hover:bg-[#F8F7F4] focus:outline-none focus:ring-2 focus:ring-[#3B6D11]"
          >
            Chiudi
          </button>
          <button
            onClick={onClose}
            className="rounded-lg bg-[#3B6D11] px-4 py-2 text-sm font-semibold text-[#EAF3DE] hover:bg-[#27500A] focus:outline-none focus:ring-2 focus:ring-[#3B6D11]"
          >
            Ho capito
          </button>
        </div>
      </div>
    </div>
  )
}
