'use client'

import { useState } from 'react'
import Link from 'next/link'

interface PlayerVideoSectionsProps {
  playerId: string
}

export default function PlayerVideoSections({ playerId }: PlayerVideoSectionsProps) {
  const [activeVideoTab, setActiveVideoTab] = useState<'heatmap' | 'clips'>('heatmap')

  return (
    <div className="space-y-6">
      {/* Movement & Heatmap Section */}
      <section className="bg-white rounded-lg shadow p-6">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-semibold text-gray-800">🔥 Movement & Heatmap</h3>
          <Link
            href={`/video-analysis?playerId=${playerId}`}
            className="text-sm text-blue-600 hover:text-blue-800"
          >
            Visualizza dettaglio →
          </Link>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {/* Heatmap Visualization */}
          <div>
            <div className="bg-gradient-to-br from-green-700 to-green-600 rounded-lg aspect-video flex items-center justify-center relative overflow-hidden">
              {/* Field representation */}
              <div className="absolute inset-0 border-4 border-white/30"></div>
              <div className="absolute left-1/2 top-0 bottom-0 w-0.5 bg-white/30"></div>

              {/* Simulated heatmap */}
              <div className="absolute inset-0">
                <div className="absolute top-1/3 left-1/2 w-24 h-24 bg-red-500/40 blur-2xl rounded-full"></div>
                <div className="absolute top-1/2 left-1/3 w-32 h-32 bg-yellow-500/30 blur-2xl rounded-full"></div>
              </div>

              <p className="text-white text-xs font-semibold z-10 bg-black/50 px-3 py-1 rounded">
                Heatmap Ultime 5 Partite
              </p>
            </div>

            <div className="mt-3 flex items-center justify-center gap-4 text-xs">
              <div className="flex items-center gap-1">
                <div className="w-3 h-3 bg-blue-400 rounded"></div>
                <span className="text-gray-600">Bassa</span>
              </div>
              <div className="flex items-center gap-1">
                <div className="w-3 h-3 bg-yellow-400 rounded"></div>
                <span className="text-gray-600">Media</span>
              </div>
              <div className="flex items-center gap-1">
                <div className="w-3 h-3 bg-red-400 rounded"></div>
                <span className="text-gray-600">Alta</span>
              </div>
            </div>
          </div>

          {/* Movement Stats */}
          <div className="space-y-4">
            <div>
              <h4 className="text-sm font-semibold text-gray-700 mb-3">Metriche Movimento</h4>
              <div className="space-y-3">
                <div className="flex justify-between items-center">
                  <span className="text-sm text-gray-600">Km medi per partita:</span>
                  <span className="text-sm font-bold text-gray-900">9.8 km</span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-sm text-gray-600">Velocità media:</span>
                  <span className="text-sm font-bold text-gray-900">4.2 m/s</span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-sm text-gray-600">Sprint totali:</span>
                  <span className="text-sm font-bold text-gray-900">38</span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-sm text-gray-600">Zona prevalente:</span>
                  <span className="text-sm font-bold text-gray-900">Centrocampo</span>
                </div>
              </div>
            </div>

            <div className="pt-4 border-t border-gray-200">
              <h4 className="text-sm font-semibold text-gray-700 mb-2">Zone Campo</h4>
              <div className="grid grid-cols-3 gap-2">
                <div className="bg-gray-50 rounded p-2 text-center">
                  <p className="text-xs text-gray-500">Difensiva</p>
                  <p className="text-sm font-bold text-gray-900">25%</p>
                </div>
                <div className="bg-gray-50 rounded p-2 text-center">
                  <p className="text-xs text-gray-500">Centro</p>
                  <p className="text-sm font-bold text-gray-900">48%</p>
                </div>
                <div className="bg-gray-50 rounded p-2 text-center">
                  <p className="text-xs text-gray-500">Offensiva</p>
                  <p className="text-sm font-bold text-gray-900">27%</p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Video Clips Section */}
      <section className="bg-white rounded-lg shadow p-6">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-semibold text-gray-800">🎬 Video Clips</h3>
          <Link
            href={`/video-analysis?playerId=${playerId}`}
            className="text-sm text-blue-600 hover:text-blue-800"
          >
            Vedi tutte le clip →
          </Link>
        </div>

        <div className="space-y-3">
          {/* Sample clips (in real app, fetch from API) */}
          <div className="flex items-center gap-4 p-3 bg-gray-50 rounded-lg hover:bg-gray-100 transition-colors cursor-pointer">
            <div className="w-20 h-20 bg-gray-300 rounded flex items-center justify-center flex-shrink-0">
              <span className="text-2xl">⚽</span>
            </div>
            <div className="flex-1">
              <p className="text-sm font-semibold text-gray-900">Gol vs Juventus</p>
              <p className="text-xs text-gray-500">Partita • 2024-11-10 • 10s</p>
            </div>
            <button className="text-sm text-blue-600 hover:text-blue-800">▶ Play</button>
          </div>

          <div className="flex items-center gap-4 p-3 bg-gray-50 rounded-lg hover:bg-gray-100 transition-colors cursor-pointer">
            <div className="w-20 h-20 bg-gray-300 rounded flex items-center justify-center flex-shrink-0">
              <span className="text-2xl">🎯</span>
            </div>
            <div className="flex-1">
              <p className="text-sm font-semibold text-gray-900">Assist chiave</p>
              <p className="text-xs text-gray-500">Allenamento • 2024-11-12 • 8s</p>
            </div>
            <button className="text-sm text-blue-600 hover:text-blue-800">▶ Play</button>
          </div>

          <div className="flex items-center gap-4 p-3 bg-gray-50 rounded-lg hover:bg-gray-100 transition-colors cursor-pointer">
            <div className="w-20 h-20 bg-gray-300 rounded flex items-center justify-center flex-shrink-0">
              <span className="text-2xl">🏃</span>
            </div>
            <div className="flex-1">
              <p className="text-sm font-semibold text-gray-900">Sprint vincente</p>
              <p className="text-xs text-gray-500">Partita • 2024-11-08 • 12s</p>
            </div>
            <button className="text-sm text-blue-600 hover:text-blue-800">▶ Play</button>
          </div>
        </div>

        {/* Empty state */}
        {/*
        <div className="text-center py-8">
          <p className="text-sm text-gray-500">Nessuna clip video disponibile per questo giocatore.</p>
          <Link
            href={`/video-analysis?playerId=${playerId}`}
            className="mt-3 inline-block text-sm text-blue-600 hover:text-blue-800"
          >
            Genera clip →
          </Link>
        </div>
        */}
      </section>
    </div>
  )
}
