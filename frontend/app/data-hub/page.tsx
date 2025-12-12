'use client'

import { useState } from 'react'
import Link from 'next/link'
import DataHubGuideModal from '@/components/data-hub/DataHubGuideModal'

export default function DataHubPage() {
  const [showGuide, setShowGuide] = useState(false)
  return (
    <div className="container mx-auto px-4 py-8">
      <div className="mb-8">
        <div className="flex flex-col gap-3 lg:flex-row lg:items-start lg:justify-between">
          <div>
            <h1 className="text-3xl font-bold text-gray-900 mb-2">Data Hub</h1>
            <p className="text-gray-600">
              Gestione centralizzata di import dati, questionari e integrazioni esterne
            </p>
          </div>
          <button
            type="button"
            onClick={() => setShowGuide(true)}
            className="rounded-xl border border-blue-200 bg-blue-50 px-4 py-2 text-sm font-semibold text-blue-700 hover:bg-blue-100 focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            Apri guida rapida
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Card 1: Import CSV */}
        <Link
          href="/data-hub/csv"
          className="bg-white rounded-lg shadow p-8 hover:shadow-lg transition-shadow border border-gray-200"
        >
          <div className="flex items-center mb-4">
            <div className="w-12 h-12 bg-blue-100 rounded-lg flex items-center justify-center mr-4">
              <svg
                className="w-6 h-6 text-blue-600"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12"
                />
              </svg>
            </div>
            <h2 className="text-xl font-semibold text-gray-900">Import CSV</h2>
          </div>
          <p className="text-gray-600">
            Carica file CSV per importare giocatori, sessioni, dati wellness e metriche
          </p>
        </Link>

        {/* Card 2: Stato Import */}
        <Link
          href="/data-hub/jobs"
          className="bg-white rounded-lg shadow p-8 hover:shadow-lg transition-shadow border border-gray-200"
        >
          <div className="flex items-center mb-4">
            <div className="w-12 h-12 bg-green-100 rounded-lg flex items-center justify-center mr-4">
              <svg
                className="w-6 h-6 text-green-600"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4"
                />
              </svg>
            </div>
            <h2 className="text-xl font-semibold text-gray-900">Stato Import</h2>
          </div>
          <p className="text-gray-600">
            Monitora lo stato di tutti i job di importazione dati in tempo reale
          </p>
        </Link>

        {/* Card 3: Sensori & Webhook */}
        <div className="bg-white rounded-lg shadow p-8 border border-gray-200 opacity-60">
          <div className="flex items-center mb-4">
            <div className="w-12 h-12 bg-purple-100 rounded-lg flex items-center justify-center mr-4">
              <svg
                className="w-6 h-6 text-purple-600"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M13 10V3L4 14h7v7l9-11h-7z"
                />
              </svg>
            </div>
            <h2 className="text-xl font-semibold text-gray-900">Sensori & Webhook</h2>
          </div>
          <p className="text-gray-600">
            Integrazione con sensori GPS, accelerometri e webhook esterni
          </p>
          <p className="text-xs text-gray-400 mt-2">Disponibile prossimamente</p>
        </div>

        {/* Card 4: Questionari Giocatori */}
        <Link
          href="/questionnaires"
          className="bg-white rounded-lg shadow p-8 hover:shadow-lg transition-shadow border border-gray-200"
        >
          <div className="flex items-center mb-4">
            <div className="w-12 h-12 bg-orange-100 rounded-lg flex items-center justify-center mr-4">
              <svg
                className="w-6 h-6 text-orange-600"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
                />
              </svg>
            </div>
            <h2 className="text-xl font-semibold text-gray-900">Questionari Giocatori</h2>
          </div>
          <p className="text-gray-600">
            Gestisci questionari psicologici, wellness e lifestyle per i tuoi atleti
          </p>
        </Link>
      </div>
      <DataHubGuideModal open={showGuide} onClose={() => setShowGuide(false)} />
    </div>
  )
}
