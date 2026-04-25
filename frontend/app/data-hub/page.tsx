'use client'

import { useState } from 'react'
import Link from 'next/link'
import DataHubGuideModal from '@/components/data-hub/DataHubGuideModal'

const hubCards = [
  {
    title: 'Import CSV',
    description: 'Carica file CSV per roster, sessioni, wellness e metriche performance.',
    href: '/data-hub/csv',
    accent: '#185FA5',
    action: 'Apri import',
    icon: (
      <svg width="24" height="24" viewBox="0 0 24 24" fill="none" aria-hidden="true">
        <path d="M12 4v10m0 0l4-4m-4 4l-4-4" stroke="#185FA5" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
        <path d="M5 18h14" stroke="#185FA5" strokeWidth="1.8" strokeLinecap="round" />
      </svg>
    ),
  },
  {
    title: 'Stato Import',
    description: 'Monitora job, righe processate, errori e file recenti in un unico pannello.',
    href: '/data-hub/jobs',
    accent: '#3B6D11',
    action: 'Vedi job',
    icon: (
      <svg width="24" height="24" viewBox="0 0 24 24" fill="none" aria-hidden="true">
        <path d="M7 6h10M7 12h10M7 18h6" stroke="#3B6D11" strokeWidth="1.8" strokeLinecap="round" />
        <circle cx="18" cy="18" r="2.5" fill="#3B6D11" />
      </svg>
    ),
  },
  {
    title: 'Sensori & Webhook',
    description: 'Prepara l’ingresso di device, webhook e feed esterni nel Data Hub.',
    href: '#',
    accent: '#534AB7',
    action: 'Prossimamente',
    disabled: true,
    icon: (
      <svg width="24" height="24" viewBox="0 0 24 24" fill="none" aria-hidden="true">
        <path d="M12 5v14M5 12h14" stroke="#534AB7" strokeWidth="1.8" strokeLinecap="round" />
        <circle cx="12" cy="12" r="8" stroke="#534AB7" strokeWidth="1.8" />
      </svg>
    ),
  },
  {
    title: 'Questionari Giocatori',
    description: 'Gestisci somministrazioni, link pubblici e storico delle risposte atleta.',
    href: '/questionnaires',
    accent: '#EF9F27',
    action: 'Apri questionari',
    icon: (
      <svg width="24" height="24" viewBox="0 0 24 24" fill="none" aria-hidden="true">
        <path d="M8 7h8M8 12h8M8 17h5" stroke="#854F0B" strokeWidth="1.8" strokeLinecap="round" />
        <path d="M6 4h12a1 1 0 011 1v14a1 1 0 01-1 1H6a1 1 0 01-1-1V5a1 1 0 011-1z" stroke="#854F0B" strokeWidth="1.8" />
      </svg>
    ),
  },
]

export default function DataHubPage() {
  const [showGuide, setShowGuide] = useState(false)

  return (
    <div className="ng-page" style={{ maxWidth: 1200, padding: '28px 32px' }}>
      <header
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'flex-start',
          gap: 16,
          flexWrap: 'wrap',
          marginBottom: 24,
        }}
      >
        <div>
          <h1 className="page-title">Data Hub</h1>
          <p style={{ marginTop: 6, fontSize: 13, color: 'var(--ng-gray-400)' }}>
            Gestione centralizzata di import dati, questionari e integrazioni esterne.
          </p>
        </div>
        <button type="button" onClick={() => setShowGuide(true)} className="ng-btn">
          Apri guida rapida
        </button>
      </header>

      <section style={{ display: 'grid', gridTemplateColumns: 'repeat(2, minmax(0, 1fr))', gap: 16 }}>
        {hubCards.map((card) =>
          card.disabled ? (
            <article
              key={card.title}
              style={{
                background: '#fff',
                border: '0.5px solid #D3D1C7',
                borderTop: `2px solid ${card.accent}`,
                borderRadius: 12,
                padding: 18,
                opacity: 0.68,
              }}
            >
              <div
                style={{
                  width: 40,
                  height: 40,
                  borderRadius: 10,
                  background: `${card.accent}14`,
                  display: 'inline-flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                }}
              >
                {card.icon}
              </div>
              <div style={{ marginTop: 14, fontSize: 14, fontWeight: 600, color: '#1A1917' }}>{card.title}</div>
              <div style={{ marginTop: 8, fontSize: 12, color: '#888780', lineHeight: 1.5 }}>{card.description}</div>
              <button type="button" className="ng-btn" style={{ marginTop: 16 }}>
                {card.action}
              </button>
            </article>
          ) : (
            <Link key={card.title} href={card.href} style={{ textDecoration: 'none' }}>
              <article
                className="ng-dashboard-module"
                style={{
                  background: '#fff',
                  border: '0.5px solid #D3D1C7',
                  borderTop: `2px solid ${card.accent}`,
                  borderRadius: 12,
                  padding: 18,
                  minHeight: 190,
                }}
              >
                <div
                  style={{
                    width: 40,
                    height: 40,
                    borderRadius: 10,
                    background: `${card.accent}14`,
                    display: 'inline-flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                  }}
                >
                  {card.icon}
                </div>
                <div style={{ marginTop: 14, fontSize: 14, fontWeight: 600, color: '#1A1917' }}>{card.title}</div>
                <div style={{ marginTop: 8, fontSize: 12, color: '#888780', lineHeight: 1.5 }}>{card.description}</div>
                <div className="ng-btn ng-btn-primary" style={{ marginTop: 16, width: 'fit-content' }}>
                  {card.action}
                </div>
              </article>
            </Link>
          )
        )}
      </section>

      <DataHubGuideModal open={showGuide} onClose={() => setShowGuide(false)} />
    </div>
  )
}
