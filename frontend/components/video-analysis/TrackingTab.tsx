'use client'

import { useState } from 'react'

export default function TrackingTab() {
  const [selectedVideo, setSelectedVideo] = useState<string | null>(null)
  const [selectedPlayer, setSelectedPlayer] = useState<string | null>(null)

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-xl font-semibold text-gray-800">Player Tracking</h2>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Filters */}
        <div className="lg:col-span-1">
          <div className="bg-white rounded-lg shadow p-6">
            <h3 className="text-sm font-semibold text-gray-700 mb-4">Filtri</h3>

            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Video</label>
                <select
                  className="w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
                  value={selectedVideo || ''}
                  onChange={(e) => setSelectedVideo(e.target.value)}
                >
                  <option value="">Seleziona video...</option>
                  <option value="video1">Partita vs Juventus - 2024-11-10</option>
                  <option value="video2">Allenamento - 2024-11-12</option>
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Giocatore</label>
                <select
                  className="w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
                  value={selectedPlayer || ''}
                  onChange={(e) => setSelectedPlayer(e.target.value)}
                >
                  <option value="">Tutti i giocatori</option>
                  <option value="player1">Mario Rossi</option>
                  <option value="player2">Luigi Bianchi</option>
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Periodo</label>
                <select className="w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500">
                  <option value="">Intero match</option>
                  <option value="1">Primo Tempo</option>
                  <option value="2">Secondo Tempo</option>
                </select>
              </div>
            </div>
          </div>

          {/* Tracking Stats */}
          <div className="bg-white rounded-lg shadow p-6 mt-6">
            <h3 className="text-sm font-semibold text-gray-700 mb-4">Statistiche Movimento</h3>
            <div className="space-y-3">
              <div className="flex justify-between">
                <span className="text-sm text-gray-600">Distanza totale:</span>
                <span className="text-sm font-semibold text-gray-900">8.2 km</span>
              </div>
              <div className="flex justify-between">
                <span className="text-sm text-gray-600">Velocità media:</span>
                <span className="text-sm font-semibold text-gray-900">4.3 m/s</span>
              </div>
              <div className="flex justify-between">
                <span className="text-sm text-gray-600">Velocità max:</span>
                <span className="text-sm font-semibold text-gray-900">8.9 m/s</span>
              </div>
              <div className="flex justify-between">
                <span className="text-sm text-gray-600">Sprint:</span>
                <span className="text-sm font-semibold text-gray-900">42</span>
              </div>
            </div>
          </div>
        </div>

        {/* Video Player & Field Tracking */}
        <div className="lg:col-span-2">
          <div className="bg-white rounded-lg shadow p-6 mb-6">
            <h3 className="text-sm font-semibold text-gray-700 mb-4">Video Player</h3>
            <div className="bg-gray-900 rounded-lg aspect-video flex items-center justify-center">
              <p className="text-white text-sm">
                {selectedVideo ? '🎥 Video Player (da implementare con libreria video)' : 'Seleziona un video per visualizzarlo'}
              </p>
            </div>
          </div>

          <div className="bg-white rounded-lg shadow p-6">
            <h3 className="text-sm font-semibold text-gray-700 mb-4">Campo 2D - Tracce Giocatore</h3>
            <div className="bg-green-600 rounded-lg aspect-[2/1] flex items-center justify-center relative overflow-hidden">
              {/* Simple field representation */}
              <div className="absolute inset-0 border-4 border-white opacity-50"></div>
              <div className="absolute left-1/2 top-0 bottom-0 w-0.5 bg-white opacity-50"></div>
              <p className="text-white text-sm z-10">
                {selectedPlayer ? '📍 Tracking Path Visualization (Canvas 2D)' : 'Seleziona un giocatore'}
              </p>
            </div>
          </div>
        </div>
      </div>

      <div className="mt-6 bg-yellow-50 border border-yellow-200 rounded-md p-4">
        <p className="text-sm text-yellow-800">
          💡 <strong>Prossimi sviluppi:</strong> Integrazione libreria video (Video.js/Plyr), rendering Canvas 2D per tracce movimento, sync video-campo in real-time.
        </p>
      </div>
    </div>
  )
}
