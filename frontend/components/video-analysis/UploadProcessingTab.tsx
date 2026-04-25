'use client'

import { useEffect, useState } from 'react'
import { fetchVideos } from '@/lib/api/video-analysis'
import type { VideoAssetListItem } from '@/types/video-analysis'

export default function UploadProcessingTab() {
  const [videos, setVideos] = useState<VideoAssetListItem[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    loadVideos()
  }, [])

  const loadVideos = async () => {
    try {
      setLoading(true)
      setError(null)
      const response = await fetchVideos({ page: 1, pageSize: 50 })
      setVideos(response.items)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Errore nel caricamento dei video')
    } finally {
      setLoading(false)
    }
  }

  const getStatusBadge = (status: string) => {
    const badges: Record<string, { color: string; label: string }> = {
      pending: { color: 'bg-[#F1EFE8] text-[#5F5E5A]', label: 'In Attesa' },
      queued: { color: 'bg-[#FAEEDA] text-[#633806]', label: 'In Coda' },
      processing: { color: 'bg-[#E6F1FB] text-[#0C447C]', label: 'Elaborazione' },
      completed: { color: 'bg-[#EAF3DE] text-[#27500A]', label: 'Completato' },
      error: { color: 'bg-[#FCEBEB] text-[#791F1F]', label: 'Errore' },
    }
    const badge = badges[status] || { color: 'bg-[#F1EFE8] text-[#5F5E5A]', label: status }
    return (
      <span className={`inline-flex rounded-full px-2 py-1 text-xs font-semibold ${badge.color}`}>
        {badge.label}
      </span>
    )
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-xl font-semibold text-[#1A1917]">Gestione Video</h2>
        <button
          type="button"
          className="inline-flex items-center rounded-lg bg-[#185FA5] px-4 py-2 text-sm font-semibold text-white shadow-sm hover:bg-[#0C447C] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#185FA5]"
        >
          <span className="mr-2">📤</span>
          Carica Video
        </button>
      </div>

      <div className="rounded-xl border border-[#D3D1C7] bg-white p-6 shadow-sm">
        {loading && (
          <div className="text-center py-12">
            <div className="inline-block h-8 w-8 animate-spin rounded-full border-b-2 border-[#185FA5]"></div>
            <p className="mt-2 text-sm text-[#888780]">Caricamento video...</p>
          </div>
        )}

        {error && (
          <div className="rounded-xl border border-[#F7C1C1] bg-[#FCEBEB] p-4">
            <p className="text-sm text-[#791F1F]">{error}</p>
          </div>
        )}

        {!loading && !error && videos.length === 0 && (
          <div className="text-center py-12">
            <svg
              className="mx-auto h-12 w-12 text-[#888780]"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
              aria-hidden="true"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M7 4v16M17 4v16M3 8h4m10 0h4M3 12h18M3 16h4m10 0h4M4 20h16a1 1 0 001-1V5a1 1 0 00-1-1H4a1 1 0 00-1 1v14a1 1 0 001 1z"
              />
            </svg>
            <h3 className="mt-2 text-sm font-semibold text-[#1A1917]">Nessun video caricato</h3>
            <p className="mt-1 text-sm text-[#888780]">
              Inizia caricando il tuo primo video di una sessione o partita.
            </p>
          </div>
        )}

        {!loading && !error && videos.length > 0 && (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-[#D3D1C7]">
              <thead className="bg-[#F8F7F4]">
                <tr>
                  <th className="px-6 py-3 text-left text-xs font-semibold uppercase tracking-[0.07em] text-[#888780]">
                    Titolo
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-semibold uppercase tracking-[0.07em] text-[#888780]">
                    Durata
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-semibold uppercase tracking-[0.07em] text-[#888780]">
                    Stato
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-semibold uppercase tracking-[0.07em] text-[#888780]">
                    Caricato il
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-semibold uppercase tracking-[0.07em] text-[#888780]">
                    Azioni
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#F1EFE8] bg-white">
                {videos.map((video) => (
                  <tr key={video.id} className="hover:bg-[#F8F7F4]">
                    <td className="px-6 py-4 whitespace-nowrap">
                      <div className="flex items-center">
                        {video.thumbnail_path ? (
                          <img
                            src={video.thumbnail_path}
                            alt={video.title}
                            className="h-10 w-10 rounded object-cover mr-3"
                          />
                        ) : (
                          <div className="mr-3 flex h-10 w-10 items-center justify-center rounded bg-[#F1EFE8]">
                            🎥
                          </div>
                        )}
                        <div className="text-sm font-medium text-[#1A1917]">{video.title}</div>
                      </div>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      <div className="font-mono text-sm text-[#1A1917]">
                        {video.duration_seconds
                          ? `${Math.floor(video.duration_seconds / 60)}:${String(Math.floor(video.duration_seconds % 60)).padStart(2, '0')}`
                          : '-'}
                      </div>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      {getStatusBadge(video.processing_status)}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap font-mono text-sm text-[#5F5E5A]">
                      {new Date(video.created_at).toLocaleDateString('it-IT')}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm font-medium">
                      <button
                        type="button"
                        className="mr-4 text-[#185FA5] hover:text-[#0C447C]"
                      >
                        Visualizza
                      </button>
                      <button
                        type="button"
                        className="text-[#5F5E5A] hover:text-[#1A1917]"
                      >
                        Elimina
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <div className="mt-6 rounded-xl border border-[#C8DDF4] bg-[#E6F1FB] p-4">
        <h3 className="mb-2 text-sm font-semibold text-[#0C447C]">ℹ️ Come funziona</h3>
        <ul className="list-inside list-disc space-y-1 text-sm text-[#0C447C]">
          <li>Seleziona una sessione (allenamento/partita) dal menu</li>
          <li>Carica il video in formato MP4, MOV o AVI</li>
          <li>Il sistema elabora automaticamente il video estraendo tracking e eventi</li>
          <li>Una volta completato, puoi visualizzare tracking, heatmap e generare clip</li>
        </ul>
      </div>
    </div>
  )
}
