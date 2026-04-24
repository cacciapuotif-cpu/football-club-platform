'use client'

import { useMemo, useState } from 'react'
import {
  Clapperboard,
  Film,
  Map,
  Pause,
  Play,
  SkipBack,
  SkipForward,
  Upload,
} from 'lucide-react'

type TabKey = 'upload' | 'tracking' | 'heatmap' | 'events'

const teams = ['Prima Squadra', 'U19', 'U17']
const videos = [
  { id: 'vid-1', title: 'Matchday vs Aurora', date: '24 Apr 2026', team: 'Prima Squadra', status: 'ready' as const },
  { id: 'vid-2', title: 'Allenamento tattico', date: '23 Apr 2026', team: 'Prima Squadra', status: 'processing' as const },
]

const events = [
  { id: 'e1', type: 'Goal', title: 'Gol di Neri', timestamp: '12:24' },
  { id: 'e2', type: 'Pressione', title: 'Recupero alto di Serra', timestamp: '24:52' },
  { id: 'e3', type: 'Clip', title: 'Transizione positiva', timestamp: '41:08' },
]

const trackingStats = [
  ['Distanza totale', '8.2 km'],
  ['Velocita media', '4.3 m/s'],
  ['Velocita max', '8.9 m/s'],
  ['Sprint', '42'],
]

export default function VideoAnalysisPage() {
  const [activeTab, setActiveTab] = useState<TabKey>('upload')
  const [team, setTeam] = useState(teams[0])
  const [selectedVideo, setSelectedVideo] = useState('vid-1')
  const [selectedPlayer, setSelectedPlayer] = useState('Luca Bianchi')
  const [selectedPeriod, setSelectedPeriod] = useState('Intero match')
  const [selectedEvents, setSelectedEvents] = useState<string[]>(['e1'])

  const clipCount = selectedEvents.length
  const selectedVideoItem = useMemo(() => videos.find((video) => video.id === selectedVideo), [selectedVideo])

  const toggleEvent = (id: string) => {
    setSelectedEvents((current) => (current.includes(id) ? current.filter((value) => value !== id) : [...current, id]))
  }

  return (
    <div className="ng-page">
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
          <h1 className="page-title" style={{ color: 'var(--ng-teal-600)' }}>
            Video Analysis
          </h1>
          <p style={{ marginTop: 6, fontSize: 13, color: 'var(--ng-gray-400)' }}>
            Tracking, heatmap ed eventi clip in un flusso operativo unico.
          </p>
        </div>
        <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
          <select className="ng-select" value={team} onChange={(event) => setTeam(event.target.value)} style={{ minWidth: 180 }}>
            {teams.map((item) => (
              <option key={item}>{item}</option>
            ))}
          </select>
          <button type="button" className="ng-btn ng-btn-primary">
            <Upload size={15} />
            Carica Video
          </button>
        </div>
      </header>

      <div className="ng-tab-bar" style={{ marginBottom: 24 }}>
        {[
          ['upload', 'Upload & Processing'],
          ['tracking', 'Tracking'],
          ['heatmap', 'Heatmap'],
          ['events', 'Eventi & Clip'],
        ].map(([key, label]) => (
          <button
            key={key}
            type="button"
            className={`ng-tab ${activeTab === key ? 'active' : ''}`}
            onClick={() => setActiveTab(key as TabKey)}
          >
            {label}
          </button>
        ))}
      </div>

      {activeTab === 'upload' ? (
        <section className="ng-card" style={{ padding: 24 }}>
          <button
            type="button"
            style={{
              width: '100%',
              border: '2px dashed var(--ng-gray-200)',
              borderRadius: 12,
              padding: 40,
              textAlign: 'center',
              background: '#fff',
              transition: 'var(--ng-transition)',
              cursor: 'pointer',
            }}
          >
            <Upload size={28} style={{ color: 'var(--ng-green-600)' }} />
            <div style={{ marginTop: 10, fontSize: 14, fontWeight: 500, color: 'var(--ng-gray-900)' }}>
              Trascina video o clicca per caricare
            </div>
            <div style={{ marginTop: 6, fontSize: 11, color: 'var(--ng-gray-400)' }}>MP4, MOV, AVI fino a 2GB</div>
          </button>

          <div style={{ marginTop: 24 }}>
            <div className="section-label" style={{ marginBottom: 12 }}>
              Libreria video
            </div>
            <div style={{ display: 'grid', gap: 10 }}>
              {videos.map((video) => {
                const ready = video.status === 'ready'
                return (
                  <article
                    key={video.id}
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      gap: 16,
                      padding: 12,
                      border: '0.5px solid var(--ng-gray-200)',
                      borderRadius: 12,
                      background: '#fff',
                    }}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                      <div
                        style={{
                          width: 56,
                          height: 40,
                          borderRadius: 8,
                          background: 'var(--ng-gray-100)',
                          display: 'inline-flex',
                          alignItems: 'center',
                          justifyContent: 'center',
                          color: 'var(--ng-gray-400)',
                        }}
                      >
                        <Film size={18} />
                      </div>
                      <div>
                        <div style={{ fontSize: 13, fontWeight: 600, color: 'var(--ng-gray-900)' }}>{video.title}</div>
                        <div style={{ marginTop: 3, fontSize: 11, color: 'var(--ng-gray-400)' }}>
                          {video.date} · {video.team}
                        </div>
                      </div>
                    </div>
                    <span className={`ng-pill ${ready ? 'ng-status-optimal-pill' : 'ng-status-caution-pill'}`}>
                      {ready ? 'Pronto' : 'Elaborazione'}
                    </span>
                  </article>
                )
              })}
            </div>
          </div>
        </section>
      ) : null}

      {activeTab === 'tracking' ? (
        <section
          style={{
            display: 'grid',
            gridTemplateColumns: '280px minmax(0, 1fr)',
            gap: 24,
          }}
        >
          <div style={{ display: 'grid', gap: 16 }}>
            <div className="ng-card" style={{ padding: 16 }}>
              <div className="section-label" style={{ marginBottom: 12 }}>
                Filtri
              </div>
              <div style={{ display: 'grid', gap: 12 }}>
                <select className="ng-select" value={selectedVideo} onChange={(event) => setSelectedVideo(event.target.value)}>
                  {videos.map((video) => (
                    <option key={video.id} value={video.id}>
                      {video.title}
                    </option>
                  ))}
                </select>
                <select className="ng-select" value={selectedPlayer} onChange={(event) => setSelectedPlayer(event.target.value)}>
                  <option>Luca Bianchi</option>
                  <option>Marco Serra</option>
                  <option>Andrea Neri</option>
                </select>
                <select className="ng-select" value={selectedPeriod} onChange={(event) => setSelectedPeriod(event.target.value)}>
                  <option>Intero match</option>
                  <option>Primo tempo</option>
                  <option>Secondo tempo</option>
                </select>
              </div>
            </div>

            <div className="ng-card" style={{ padding: 16 }}>
              <div className="section-label" style={{ marginBottom: 12 }}>
                Statistiche movimento
              </div>
              <div style={{ display: 'grid', gap: 10 }}>
                {trackingStats.map(([label, value]) => (
                  <div key={label} style={{ display: 'flex', justifyContent: 'space-between', gap: 12 }}>
                    <span style={{ fontSize: 13, color: 'var(--ng-gray-600)' }}>{label}</span>
                    <span className="ng-mono" style={{ fontSize: 13, fontWeight: 600, color: 'var(--ng-teal-600)' }}>
                      {value}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </div>

          <div style={{ display: 'grid', gap: 16 }}>
            <div className="ng-card" style={{ padding: 16 }}>
              <div className="section-label" style={{ marginBottom: 12 }}>
                Video player
              </div>
              <div
                style={{
                  minHeight: 280,
                  border: '0.5px solid var(--ng-gray-200)',
                  borderRadius: 12,
                  background: 'var(--ng-gray-50)',
                  display: 'flex',
                  flexDirection: 'column',
                  justifyContent: 'space-between',
                  padding: 18,
                }}
              >
                {selectedVideoItem ? (
                  <>
                    <div style={{ display: 'flex', flex: 1, alignItems: 'center', justifyContent: 'center', color: 'var(--ng-gray-400)' }}>
                      <div style={{ textAlign: 'center' }}>
                        <Clapperboard size={28} style={{ marginBottom: 10 }} />
                        <div style={{ fontSize: 13, fontWeight: 500, color: 'var(--ng-gray-900)' }}>{selectedVideoItem.title}</div>
                        <div style={{ marginTop: 4, fontSize: 11 }}>Player pronto per overlay tracking e sync timeline.</div>
                      </div>
                    </div>
                    <div>
                      <div
                        style={{
                          height: 3,
                          borderRadius: 999,
                          background: 'var(--ng-gray-200)',
                          overflow: 'hidden',
                          cursor: 'pointer',
                        }}
                      >
                        <div style={{ width: '36%', height: '100%', background: 'var(--ng-green-600)' }} />
                      </div>
                      <div style={{ display: 'flex', justifyContent: 'center', gap: 12, marginTop: 14 }}>
                        {[SkipBack, Play, Pause, SkipForward].map((Icon, index) => (
                          <button key={index} type="button" className="ng-btn" style={{ width: 36, padding: 0, justifyContent: 'center' }}>
                            <Icon size={15} />
                          </button>
                        ))}
                      </div>
                    </div>
                  </>
                ) : (
                  <div style={{ margin: 'auto', textAlign: 'center' }}>
                    <Clapperboard size={28} style={{ color: 'var(--ng-gray-400)' }} />
                    <div style={{ marginTop: 10, fontSize: 13, color: 'var(--ng-gray-900)' }}>Seleziona un video</div>
                    <button type="button" className="ng-btn ng-btn-primary" style={{ marginTop: 12 }}>
                      <Upload size={15} />
                      Carica
                    </button>
                  </div>
                )}
              </div>
            </div>

            <div className="ng-card" style={{ padding: 16 }}>
              <div className="section-label" style={{ marginBottom: 12 }}>
                Campo 2D
              </div>
              <div className="ng-field-shell" style={{ padding: 14 }}>
                <svg viewBox="0 0 600 320" style={{ width: '100%', display: 'block' }} aria-label="Tracking field">
                  <rect x="8" y="8" width="584" height="304" rx="10" fill="transparent" stroke="rgba(255,255,255,0.3)" />
                  <line x1="300" y1="8" x2="300" y2="312" stroke="rgba(255,255,255,0.3)" />
                  <circle cx="300" cy="160" r="44" fill="transparent" stroke="rgba(255,255,255,0.3)" />
                  <polyline
                    points="88,250 140,220 180,210 224,188 250,160 280,120 340,112 384,96 442,84"
                    fill="none"
                    stroke="#EAF3DE"
                    strokeWidth="5"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                  />
                  <polyline
                    points="160,78 190,98 220,124 240,150 270,194 302,230 338,250"
                    fill="none"
                    stroke="#FAEEDA"
                    strokeWidth="4"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    opacity="0.9"
                  />
                </svg>
              </div>
            </div>
          </div>
        </section>
      ) : null}

      {activeTab === 'heatmap' ? (
        <section
          style={{
            display: 'grid',
            gridTemplateColumns: '260px minmax(0, 1fr)',
            gap: 24,
          }}
        >
          <div className="ng-card" style={{ padding: 16 }}>
            <div className="section-label" style={{ marginBottom: 12 }}>
              Controlli
            </div>
            <div style={{ display: 'grid', gap: 12 }}>
              <select className="ng-select">
                <option>Luca Bianchi</option>
                <option>Marco Serra</option>
              </select>
              <select className="ng-select">
                <option>Ultimo match</option>
                <option>Ultimi 3 match</option>
              </select>
              <select className="ng-select">
                <option>Intero campo</option>
                <option>Fase offensiva</option>
              </select>
            </div>
          </div>
          <div className="ng-card" style={{ padding: 16 }}>
            <div className="section-label" style={{ marginBottom: 12 }}>
              Heatmap field
            </div>
            <div className="ng-field-shell" style={{ padding: 16 }}>
              <svg viewBox="0 0 600 320" style={{ width: '100%', display: 'block' }} aria-label="Heatmap field">
                <defs>
                  <radialGradient id="heat-a">
                    <stop offset="0%" stopColor="rgba(226,75,74,0.7)" />
                    <stop offset="100%" stopColor="rgba(226,75,74,0)" />
                  </radialGradient>
                  <radialGradient id="heat-b">
                    <stop offset="0%" stopColor="rgba(239,159,39,0.62)" />
                    <stop offset="100%" stopColor="rgba(239,159,39,0)" />
                  </radialGradient>
                </defs>
                <rect x="8" y="8" width="584" height="304" rx="10" fill="transparent" stroke="rgba(255,255,255,0.3)" />
                <line x1="300" y1="8" x2="300" y2="312" stroke="rgba(255,255,255,0.3)" />
                <circle cx="300" cy="160" r="44" fill="transparent" stroke="rgba(255,255,255,0.3)" />
                <circle cx="220" cy="142" r="96" fill="url(#heat-a)" />
                <circle cx="390" cy="116" r="72" fill="url(#heat-b)" />
                <circle cx="332" cy="224" r="82" fill="url(#heat-a)" opacity="0.72" />
              </svg>
            </div>
            <div
              style={{
                display: 'grid',
                gridTemplateColumns: 'repeat(3, minmax(0, 1fr))',
                gap: 12,
                borderTop: '0.5px solid var(--ng-gray-100)',
                marginTop: 16,
                paddingTop: 16,
              }}
            >
              {[
                ['Difensiva', '28%'],
                ['Centrocampo', '45%'],
                ['Offensiva', '27%'],
              ].map(([label, value]) => (
                <div key={label}>
                  <div className="section-label">{label}</div>
                  <div className="ng-mono" style={{ marginTop: 6, fontSize: 22, fontWeight: 600 }}>
                    {value}
                  </div>
                </div>
              ))}
            </div>
            <div style={{ display: 'flex', gap: 12, marginTop: 14, flexWrap: 'wrap' }}>
              {[
                ['#EF9F27', 'Media'],
                ['#E24B4A', 'Alta'],
                ['#FCEBEB', 'Hotspot'],
              ].map(([color, label]) => (
                <div key={label} style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 12, color: 'var(--ng-gray-600)' }}>
                  <span style={{ width: 10, height: 10, borderRadius: 99, background: color }} />
                  {label}
                </div>
              ))}
            </div>
          </div>
        </section>
      ) : null}

      {activeTab === 'events' ? (
        <section
          style={{
            display: 'grid',
            gridTemplateColumns: 'minmax(0, 1fr) 320px',
            gap: 24,
          }}
        >
          <div className="ng-card" style={{ padding: 16 }}>
            <div className="section-label" style={{ marginBottom: 12 }}>
              Timeline eventi
            </div>
            <div style={{ display: 'grid', gap: 10 }}>
              {events.map((event) => {
                const checked = selectedEvents.includes(event.id)
                return (
                  <label
                    key={event.id}
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      gap: 12,
                      padding: '12px 14px',
                      border: checked ? '0.5px solid var(--ng-green-100)' : '0.5px solid var(--ng-gray-200)',
                      background: checked ? 'var(--ng-green-50)' : '#fff',
                      borderRadius: 12,
                      cursor: 'pointer',
                    }}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                      <input type="checkbox" checked={checked} onChange={() => toggleEvent(event.id)} />
                      <Map size={16} style={{ color: 'var(--ng-teal-600)' }} />
                      <div>
                        <div style={{ fontSize: 13, fontWeight: 600, color: 'var(--ng-gray-900)' }}>{event.title}</div>
                        <div style={{ marginTop: 2, fontSize: 11, color: 'var(--ng-gray-400)' }}>{event.type}</div>
                      </div>
                    </div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                      <span className="ng-mono" style={{ fontSize: 12 }}>
                        {event.timestamp}
                      </span>
                      <button type="button" className="ng-btn" style={{ height: 30, padding: '0 12px' }}>
                        Vai
                      </button>
                    </div>
                  </label>
                )
              })}
            </div>
          </div>

          <div className="ng-card" style={{ padding: 16 }}>
            <div className="section-label" style={{ marginBottom: 12 }}>
              Generatore clip
            </div>
            <div className="ng-mono" style={{ fontSize: 24, fontWeight: 600, color: 'var(--ng-teal-600)' }}>
              {clipCount}
            </div>
            <div style={{ marginTop: 4, fontSize: 12, color: 'var(--ng-gray-400)' }}>eventi selezionati</div>
            <div style={{ display: 'grid', gap: 12, marginTop: 16 }}>
              <input className="ng-input" defaultValue="5" aria-label="Secondi prima" />
              <input className="ng-input" defaultValue="7" aria-label="Secondi dopo" />
            </div>
            <button type="button" className="ng-btn ng-btn-primary" disabled={clipCount === 0} style={{ width: '100%', justifyContent: 'center', marginTop: 16, opacity: clipCount === 0 ? 0.5 : 1 }}>
              Genera Clip
            </button>
            <div style={{ marginTop: 20, borderTop: '0.5px solid var(--ng-gray-100)', paddingTop: 14 }}>
              <div className="section-label" style={{ marginBottom: 10 }}>
                Clip generate
              </div>
              <div style={{ display: 'grid', gap: 8 }}>
                <div style={{ padding: 12, borderRadius: 10, background: 'var(--ng-gray-50)' }}>
                  <div style={{ fontSize: 13, fontWeight: 600, color: 'var(--ng-gray-900)' }}>Gol di Neri</div>
                  <div style={{ marginTop: 2, fontSize: 11, color: 'var(--ng-gray-400)' }}>10s · completato</div>
                </div>
              </div>
            </div>
          </div>
        </section>
      ) : null}
    </div>
  )
}
