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
      <section className="rounded-xl border border-[#D3D1C7] bg-white p-6 shadow-sm">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-semibold text-[#1A1917]">🔥 Movement & Heatmap</h3>
          <Link
            href={`/video-analysis?playerId=${playerId}`}
            className="text-sm text-[#185FA5] hover:text-[#0C447C]"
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
                <div className="h-3 w-3 rounded bg-[#378ADD]"></div>
                <span className="text-[#5F5E5A]">Bassa</span>
              </div>
              <div className="flex items-center gap-1">
                <div className="w-3 h-3 bg-yellow-400 rounded"></div>
                <span className="text-[#5F5E5A]">Media</span>
              </div>
              <div className="flex items-center gap-1">
                <div className="w-3 h-3 bg-red-400 rounded"></div>
                <span className="text-[#5F5E5A]">Alta</span>
              </div>
            </div>
          </div>

          {/* Movement Stats */}
          <div className="space-y-4">
            <div>
              <h4 className="mb-3 text-sm font-semibold text-[#5F5E5A]">Metriche Movimento</h4>
              <div className="space-y-3">
                <div className="flex justify-between items-center">
                  <span className="text-sm text-[#5F5E5A]">Km medi per partita:</span>
                  <span className="font-mono text-sm font-bold text-[#1A1917]">9.8 km</span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-sm text-[#5F5E5A]">Velocità media:</span>
                  <span className="font-mono text-sm font-bold text-[#1A1917]">4.2 m/s</span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-sm text-[#5F5E5A]">Sprint totali:</span>
                  <span className="font-mono text-sm font-bold text-[#1A1917]">38</span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-sm text-[#5F5E5A]">Zona prevalente:</span>
                  <span className="text-sm font-bold text-[#1A1917]">Centrocampo</span>
                </div>
              </div>
            </div>

            <div className="border-t border-[#D3D1C7] pt-4">
              <h4 className="mb-2 text-sm font-semibold text-[#5F5E5A]">Zone Campo</h4>
              <div className="grid grid-cols-3 gap-2">
                <div className="rounded-lg bg-[#F8F7F4] p-2 text-center">
                  <p className="text-xs text-[#888780]">Difensiva</p>
                  <p className="font-mono text-sm font-bold text-[#1A1917]">25%</p>
                </div>
                <div className="rounded-lg bg-[#F8F7F4] p-2 text-center">
                  <p className="text-xs text-[#888780]">Centro</p>
                  <p className="font-mono text-sm font-bold text-[#1A1917]">48%</p>
                </div>
                <div className="rounded-lg bg-[#F8F7F4] p-2 text-center">
                  <p className="text-xs text-[#888780]">Offensiva</p>
                  <p className="font-mono text-sm font-bold text-[#1A1917]">27%</p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Video Clips Section */}
      <section className="rounded-xl border border-[#D3D1C7] bg-white p-6 shadow-sm">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-semibold text-[#1A1917]">🎬 Video Clips</h3>
          <Link
            href={`/video-analysis?playerId=${playerId}`}
            className="text-sm text-[#185FA5] hover:text-[#0C447C]"
          >
            Vedi tutte le clip →
          </Link>
        </div>

        <div className="space-y-3">
          {/* Sample clips (in real app, fetch from API) */}
          <div className="flex cursor-pointer items-center gap-4 rounded-lg bg-[#F8F7F4] p-3 transition-colors hover:bg-[#F1EFE8]">
            <div className="w-20 h-20 bg-gray-300 rounded flex items-center justify-center flex-shrink-0">
              <span className="text-2xl">⚽</span>
            </div>
            <div className="flex-1">
              <p className="text-sm font-semibold text-[#1A1917]">Gol vs Juventus</p>
              <p className="text-xs text-[#888780]">Partita • 2024-11-10 • 10s</p>
            </div>
            <button className="text-sm text-[#185FA5] hover:text-[#0C447C]">▶ Play</button>
          </div>

          <div className="flex cursor-pointer items-center gap-4 rounded-lg bg-[#F8F7F4] p-3 transition-colors hover:bg-[#F1EFE8]">
            <div className="w-20 h-20 bg-gray-300 rounded flex items-center justify-center flex-shrink-0">
              <span className="text-2xl">🎯</span>
            </div>
            <div className="flex-1">
              <p className="text-sm font-semibold text-[#1A1917]">Assist chiave</p>
              <p className="text-xs text-[#888780]">Allenamento • 2024-11-12 • 8s</p>
            </div>
            <button className="text-sm text-[#185FA5] hover:text-[#0C447C]">▶ Play</button>
          </div>

          <div className="flex cursor-pointer items-center gap-4 rounded-lg bg-[#F8F7F4] p-3 transition-colors hover:bg-[#F1EFE8]">
            <div className="w-20 h-20 bg-gray-300 rounded flex items-center justify-center flex-shrink-0">
              <span className="text-2xl">🏃</span>
            </div>
            <div className="flex-1">
              <p className="text-sm font-semibold text-[#1A1917]">Sprint vincente</p>
              <p className="text-xs text-[#888780]">Partita • 2024-11-08 • 12s</p>
            </div>
            <button className="text-sm text-[#185FA5] hover:text-[#0C447C]">▶ Play</button>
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
