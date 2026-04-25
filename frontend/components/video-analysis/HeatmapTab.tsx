'use client'

import { useState } from 'react'

export default function HeatmapTab() {
  const [viewType, setViewType] = useState<'player' | 'team'>('player')
  const [selectedPlayer, setSelectedPlayer] = useState<string>('')
  const [selectedTeam, setSelectedTeam] = useState<string>('')

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-xl font-semibold text-[#1A1917]">Heatmap Analisi</h2>

        <div className="flex gap-2">
          <button
            type="button"
            onClick={() => setViewType('player')}
            className={`px-4 py-2 rounded-md text-sm font-medium transition-colors ${
              viewType === 'player'
                ? 'bg-[#185FA5] text-white'
                : 'bg-[#F1EFE8] text-[#5F5E5A] hover:bg-[#E6F1FB]'
            }`}
          >
            👤 Giocatore
          </button>
          <button
            type="button"
            onClick={() => setViewType('team')}
            className={`px-4 py-2 rounded-md text-sm font-medium transition-colors ${
              viewType === 'team'
                ? 'bg-[#185FA5] text-white'
                : 'bg-[#F1EFE8] text-[#5F5E5A] hover:bg-[#E6F1FB]'
            }`}
          >
            🏆 Squadra
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        {/* Filters */}
        <div className="lg:col-span-1">
          <div className="rounded-xl border border-[#D3D1C7] bg-white p-6 shadow-sm">
            <h3 className="mb-4 text-sm font-semibold text-[#5F5E5A]">Filtri</h3>

            <div className="space-y-4">
              {viewType === 'player' ? (
                <div>
                  <label className="mb-1 block text-sm font-medium text-[#5F5E5A]">
                    Giocatore
                  </label>
                  <select
                    className="w-full rounded-lg border border-[#D3D1C7] shadow-sm focus:border-[#185FA5] focus:ring-[#C8DDF4]"
                    value={selectedPlayer}
                    onChange={(e) => setSelectedPlayer(e.target.value)}
                  >
                    <option value="">Seleziona...</option>
                    <option value="player1">Mario Rossi</option>
                    <option value="player2">Luigi Bianchi</option>
                  </select>
                </div>
              ) : (
                <div>
                  <label className="mb-1 block text-sm font-medium text-[#5F5E5A]">Squadra</label>
                  <select
                    className="w-full rounded-lg border border-[#D3D1C7] shadow-sm focus:border-[#185FA5] focus:ring-[#C8DDF4]"
                    value={selectedTeam}
                    onChange={(e) => setSelectedTeam(e.target.value)}
                  >
                    <option value="">Seleziona...</option>
                    <option value="team1">Primavera U19</option>
                    <option value="team2">Juniores U17</option>
                  </select>
                </div>
              )}

              <div>
                <label className="mb-1 block text-sm font-medium text-[#5F5E5A]">Sessione</label>
                <select className="w-full rounded-lg border border-[#D3D1C7] shadow-sm focus:border-[#185FA5] focus:ring-[#C8DDF4]">
                  <option value="">Seleziona...</option>
                  <option value="session1">Partita vs Juventus - 2024-11-10</option>
                  <option value="session2">Allenamento - 2024-11-12</option>
                </select>
              </div>

              <div>
                <label className="mb-1 block text-sm font-medium text-[#5F5E5A]">Periodo</label>
                <select className="w-full rounded-lg border border-[#D3D1C7] shadow-sm focus:border-[#185FA5] focus:ring-[#C8DDF4]">
                  <option value="">Intero match</option>
                  <option value="1">Primo Tempo</option>
                  <option value="2">Secondo Tempo</option>
                </select>
              </div>
            </div>
          </div>

          {/* Heatmap Stats */}
          <div className="mt-6 rounded-xl border border-[#D3D1C7] bg-white p-6 shadow-sm">
            <h3 className="mb-4 text-sm font-semibold text-[#5F5E5A]">Metriche</h3>
            <div className="space-y-3">
              <div className="flex justify-between">
                <span className="text-sm text-[#5F5E5A]">Zona prevalente:</span>
                <span className="text-sm font-semibold text-[#1A1917]">Centro campo</span>
              </div>
              <div className="flex justify-between">
                <span className="text-sm text-[#5F5E5A]">Copertura campo:</span>
                <span className="font-mono text-sm font-semibold text-[#1A1917]">68%</span>
              </div>
              <div className="flex justify-between">
                <span className="text-sm text-[#5F5E5A]">Pressing alto:</span>
                <span className="font-mono text-sm font-semibold text-[#1A1917]">32%</span>
              </div>
            </div>
          </div>
        </div>

        {/* Heatmap Visualization */}
        <div className="lg:col-span-3">
          <div className="rounded-xl border border-[#D3D1C7] bg-white p-6 shadow-sm">
            <h3 className="mb-4 text-sm font-semibold text-[#5F5E5A]">
              Heatmap {viewType === 'player' ? 'Giocatore' : 'Squadra'}
            </h3>

            {/* Heatmap Field */}
            <div className="relative">
              <div className="bg-gradient-to-br from-green-700 to-green-600 rounded-lg aspect-[2/1] flex items-center justify-center relative overflow-hidden">
                {/* Field markings */}
                <div className="absolute inset-0 border-4 border-white/30"></div>
                <div className="absolute left-1/2 top-0 bottom-0 w-0.5 bg-white/30"></div>

                {/* Heatmap overlay (simulated) */}
                <div className="absolute inset-0">
                  {/* This would be replaced with actual Canvas/SVG heatmap rendering */}
                  <div className="absolute top-1/4 left-1/3 w-32 h-32 bg-red-500/40 blur-2xl rounded-full"></div>
                  <div className="absolute top-1/2 left-1/2 w-40 h-40 bg-yellow-500/30 blur-2xl rounded-full"></div>
                  <div className="absolute top-1/3 right-1/4 w-24 h-24 bg-orange-500/35 blur-2xl rounded-full"></div>
                </div>

                <p className="text-white text-sm font-semibold z-10 bg-black/50 px-4 py-2 rounded">
                  🔥 Heatmap Visualization (Canvas/D3.js rendering)
                </p>
              </div>

              {/* Legend */}
              <div className="mt-4 flex items-center justify-center gap-6">
                <div className="flex items-center gap-2">
                  <div className="h-4 w-4 rounded bg-[#378ADD]"></div>
                  <span className="text-xs text-[#5F5E5A]">Bassa intensità</span>
                </div>
                <div className="flex items-center gap-2">
                  <div className="w-4 h-4 bg-yellow-400 rounded"></div>
                  <span className="text-xs text-[#5F5E5A]">Media intensità</span>
                </div>
                <div className="flex items-center gap-2">
                  <div className="w-4 h-4 bg-red-400 rounded"></div>
                  <span className="text-xs text-[#5F5E5A]">Alta intensità</span>
                </div>
              </div>
            </div>

            {/* Zone Analysis */}
            <div className="mt-6 grid grid-cols-3 gap-4">
              <div className="rounded-lg bg-[#F8F7F4] p-3">
                <p className="mb-1 text-xs text-[#888780]">Zona Difensiva</p>
                <p className="font-mono text-lg font-semibold text-[#1A1917]">28%</p>
              </div>
              <div className="rounded-lg bg-[#F8F7F4] p-3">
                <p className="mb-1 text-xs text-[#888780]">Zona Centrocampo</p>
                <p className="font-mono text-lg font-semibold text-[#1A1917]">45%</p>
              </div>
              <div className="rounded-lg bg-[#F8F7F4] p-3">
                <p className="mb-1 text-xs text-[#888780]">Zona Offensiva</p>
                <p className="font-mono text-lg font-semibold text-[#1A1917]">27%</p>
              </div>
            </div>
          </div>
        </div>
      </div>

      <div className="mt-6 rounded-xl border border-[#F0D7A5] bg-[#FAEEDA] p-4">
        <p className="text-sm text-[#633806]">
          💡 <strong>Prossimi sviluppi:</strong> Rendering heatmap reale con Canvas/D3.js, export PNG, confronto multi-sessione, zone personalizzate.
        </p>
      </div>
    </div>
  )
}
