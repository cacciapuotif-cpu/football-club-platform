'use client'

import Link from 'next/link'
import { useMemo, useState } from 'react'
import { AlertTriangle, Grid2X2, LayoutList, Moon, Shield } from 'lucide-react'

type WellnessRow = {
  id: string
  athlete: string
  role: string
  readiness: number
  wellness: number
  sleep: number
  acwr: number
  status: 'optimal' | 'caution' | 'danger'
}

const players: WellnessRow[] = [
  { id: '1', athlete: 'Luca Bianchi', role: 'DC', readiness: 88, wellness: 8.6, sleep: 8.1, acwr: 1.02, status: 'optimal' },
  { id: '2', athlete: 'Marco Serra', role: 'CC', readiness: 73, wellness: 7.2, sleep: 7.0, acwr: 0.78, status: 'caution' },
  { id: '3', athlete: 'Andrea Neri', role: 'ATT', readiness: 61, wellness: 6.4, sleep: 6.2, acwr: 1.49, status: 'danger' },
  { id: '4', athlete: 'Davide Riva', role: 'TS', readiness: 91, wellness: 9.0, sleep: 8.4, acwr: 1.10, status: 'optimal' },
  { id: '5', athlete: 'Simone Pini', role: 'POR', readiness: 76, wellness: 7.5, sleep: 7.4, acwr: 0.84, status: 'caution' },
  { id: '6', athlete: 'Giacomo Ferri', role: 'TD', readiness: 58, wellness: 5.9, sleep: 5.8, acwr: 1.55, status: 'danger' },
]

const teamOptions = ['Prima Squadra', 'U19', 'U17']

const statusConfig = {
  optimal: { label: 'Ottimale', accent: '#3B6D11', border: '#C0DD97', bg: '#EAF3DE' },
  caution: { label: 'Attenzione', accent: '#854F0B', border: '#FAC775', bg: '#FAEEDA' },
  danger: { label: 'Rischio', accent: '#A32D2D', border: '#F7C1C1', bg: '#FCEBEB' },
}

export default function WellnessPage() {
  const [selectedTeam, setSelectedTeam] = useState(teamOptions[0])
  const [view, setView] = useState<'grid' | 'table'>('grid')

  const summary = useMemo(() => {
    return {
      optimal: players.filter((player) => player.status === 'optimal').length,
      caution: players.filter((player) => player.status === 'caution').length,
      danger: players.filter((player) => player.status === 'danger').length,
    }
  }, [])

  return (
    <div className="ng-page">
      <header
        style={{
          display: 'flex',
          alignItems: 'flex-start',
          justifyContent: 'space-between',
          gap: 16,
          flexWrap: 'wrap',
          marginBottom: 24,
        }}
      >
        <div>
          <h1 className="page-title" style={{ color: 'var(--ng-red-600)' }}>
            Wellness Heatmap
          </h1>
          <p style={{ marginTop: 6, fontSize: 13, color: 'var(--ng-gray-400)' }}>
            Vista sintetica dello stato atleta con readiness, sonno, wellness e ACWR.
          </p>
        </div>
        <div style={{ display: 'flex', gap: 10, alignItems: 'center', flexWrap: 'wrap' }}>
          <select value={selectedTeam} onChange={(event) => setSelectedTeam(event.target.value)} className="ng-select" style={{ minWidth: 180 }}>
            {teamOptions.map((team) => (
              <option key={team} value={team}>
                {team}
              </option>
            ))}
          </select>
          <div
            style={{
              background: '#fff',
              border: '0.5px solid var(--ng-gray-200)',
              borderRadius: 8,
              padding: 4,
              display: 'inline-flex',
              gap: 4,
            }}
          >
            <button
              type="button"
              onClick={() => setView('grid')}
              className="ng-btn"
              style={{
                height: 30,
                padding: '0 12px',
                background: view === 'grid' ? 'var(--ng-red-50)' : 'transparent',
                borderColor: view === 'grid' ? '#F7C1C1' : 'transparent',
                color: view === 'grid' ? 'var(--ng-red-800)' : 'var(--ng-gray-600)',
              }}
            >
              <Grid2X2 size={14} /> Grid
            </button>
            <button
              type="button"
              onClick={() => setView('table')}
              className="ng-btn"
              style={{
                height: 30,
                padding: '0 12px',
                background: view === 'table' ? 'var(--ng-red-50)' : 'transparent',
                borderColor: view === 'table' ? '#F7C1C1' : 'transparent',
                color: view === 'table' ? 'var(--ng-red-800)' : 'var(--ng-gray-600)',
              }}
            >
              <LayoutList size={14} /> Lista
            </button>
          </div>
        </div>
      </header>

      <section
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(3, minmax(0, 1fr))',
          gap: 12,
          marginBottom: 24,
        }}
      >
        {[
          { key: 'optimal', label: 'Ottimali', icon: <Shield size={18} />, value: summary.optimal },
          { key: 'caution', label: 'Attenzione', icon: <Moon size={18} />, value: summary.caution },
          { key: 'danger', label: 'Rischio', icon: <AlertTriangle size={18} />, value: summary.danger },
        ].map((item) => {
          const conf = statusConfig[item.key as keyof typeof statusConfig]
          return (
            <article
              key={item.key}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: 14,
                background: '#fff',
                border: `0.5px solid ${conf.border}`,
                borderRadius: 10,
                padding: '14px 16px',
              }}
            >
              <div
                style={{
                  width: 38,
                  height: 38,
                  borderRadius: 10,
                  background: conf.bg,
                  color: conf.accent,
                  display: 'inline-flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                }}
              >
                {item.icon}
              </div>
              <div>
                <div className="ng-mono" style={{ fontSize: 28, fontWeight: 600, color: conf.accent }}>
                  {item.value}
                </div>
                <div style={{ fontSize: 12, color: 'var(--ng-gray-400)' }}>{item.label}</div>
              </div>
            </article>
          )
        })}
      </section>

      {view === 'grid' ? (
        <section
          style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(3, minmax(0, 1fr))',
            gap: 12,
          }}
        >
          {players.map((player) => {
            const conf = statusConfig[player.status]
            return (
              <article
                key={player.id}
                style={{
                  background: '#fff',
                  border: '0.5px solid var(--ng-gray-200)',
                  borderLeft: `3px solid ${conf.accent}`,
                  borderRadius: 12,
                  borderTopLeftRadius: 0,
                  borderBottomLeftRadius: 0,
                  padding: 16,
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', gap: 12, alignItems: 'flex-start' }}>
                  <div>
                    <div style={{ fontSize: 14, fontWeight: 600, color: conf.accent }}>{player.athlete}</div>
                    <div style={{ fontSize: 11, color: 'var(--ng-gray-400)', marginTop: 2 }}>{player.role}</div>
                  </div>
                  <div className="ng-mono" style={{ fontSize: 22, fontWeight: 600, color: conf.accent }}>
                    {player.readiness}
                  </div>
                </div>
                <div
                  style={{
                    height: 4,
                    background: 'var(--ng-gray-100)',
                    borderRadius: 99,
                    marginTop: 16,
                    overflow: 'hidden',
                  }}
                >
                  <div
                    style={{
                      width: `${player.readiness}%`,
                      height: '100%',
                      background: conf.accent,
                      transition: 'width 0.5s ease',
                    }}
                  />
                </div>
                <div
                  style={{
                    marginTop: 16,
                    display: 'grid',
                    gridTemplateColumns: 'repeat(3, minmax(0, 1fr))',
                    gap: 10,
                    textAlign: 'center',
                  }}
                >
                  {[
                    ['Wellness', `${player.wellness.toFixed(1)}/10`],
                    ['Sonno', `${player.sleep.toFixed(1)}h`],
                    ['ACWR', player.acwr.toFixed(2)],
                  ].map(([label, value]) => (
                    <div key={label}>
                      <div style={{ fontSize: 10, color: 'var(--ng-gray-400)', textTransform: 'uppercase', letterSpacing: '0.07em' }}>{label}</div>
                      <div className="ng-mono" style={{ marginTop: 6, fontSize: 15, fontWeight: 500 }}>{value}</div>
                    </div>
                  ))}
                </div>
                <Link
                  href={`/players/${player.id}`}
                  style={{
                    marginTop: 16,
                    width: '100%',
                    display: 'inline-flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    textDecoration: 'none',
                    background: `${conf.accent}12`,
                    border: `0.5px solid ${conf.accent}30`,
                    color: conf.accent,
                    borderRadius: 8,
                    height: 36,
                    fontSize: 13,
                    fontWeight: 500,
                  }}
                >
                  Apri Athlete 360 →
                </Link>
              </article>
            )
          })}
        </section>
      ) : (
        <section
          style={{
            background: '#fff',
            border: '0.5px solid var(--ng-gray-200)',
            borderRadius: 12,
            overflow: 'hidden',
          }}
        >
          <table style={{ width: '100%', borderCollapse: 'collapse' }}>
            <thead>
              <tr style={{ background: 'var(--ng-gray-100)' }}>
                {['Atleta', 'Ruolo', 'Readiness', 'Wellness', 'Sonno', 'ACWR', 'Status', 'Azioni'].map((head) => (
                  <th key={head} style={{ textAlign: 'left', padding: '12px 14px', fontSize: 10, letterSpacing: '0.07em', textTransform: 'uppercase', color: 'var(--ng-gray-400)' }}>
                    {head}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {players.map((player) => {
                const conf = statusConfig[player.status]
                const acwrColor = player.acwr > 1.4 ? 'var(--ng-red-600)' : player.acwr < 0.8 ? 'var(--ng-amber-600)' : 'var(--ng-green-600)'
                return (
                  <tr key={player.id} style={{ borderTop: '0.5px solid var(--ng-gray-100)' }}>
                    <td style={{ padding: '12px 14px', fontSize: 13, fontWeight: 600 }}>{player.athlete}</td>
                    <td style={{ padding: '12px 14px', fontSize: 13, color: 'var(--ng-gray-600)' }}>{player.role}</td>
                    <td style={{ padding: '12px 14px' }}>
                      <div className="ng-mono" style={{ fontSize: 14, fontWeight: 500 }}>{player.readiness}</div>
                      <div style={{ height: 4, marginTop: 6, background: 'var(--ng-gray-100)', borderRadius: 99, overflow: 'hidden' }}>
                        <div style={{ width: `${player.readiness}%`, height: '100%', background: conf.accent }} />
                      </div>
                    </td>
                    <td className="ng-mono" style={{ padding: '12px 14px', fontSize: 13 }}>{player.wellness.toFixed(1)}</td>
                    <td className="ng-mono" style={{ padding: '12px 14px', fontSize: 13 }}>{player.sleep.toFixed(1)}h</td>
                    <td className="ng-mono" style={{ padding: '12px 14px', fontSize: 13, color: acwrColor }}>{player.acwr.toFixed(2)}</td>
                    <td style={{ padding: '12px 14px' }}>
                      <span
                        style={{
                          display: 'inline-flex',
                          alignItems: 'center',
                          borderRadius: 20,
                          padding: '3px 8px',
                          fontSize: 10,
                          border: `0.5px solid ${conf.border}`,
                          background: conf.bg,
                          color: conf.accent,
                        }}
                      >
                        {conf.label}
                      </span>
                    </td>
                    <td style={{ padding: '12px 14px' }}>
                      <Link href={`/players/${player.id}`} style={{ color: 'var(--ng-green-600)', textDecoration: 'none', fontSize: 12, fontWeight: 500 }}>
                        Apri →
                      </Link>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </section>
      )}
    </div>
  )
}
