'use client'

import { useEffect, useState } from 'react'
import Link from 'next/link'
import { listImportJobs } from '@/lib/api/data-ingestion'
import type { DataImportJob } from '@/types/import-jobs'

function getStatusBadge(status: string) {
  const map = {
    pending: 'ng-badge-caution',
    running: 'ng-badge-info',
    done: 'ng-badge-optimal',
    failed: 'ng-badge-danger',
  } as const
  return map[status as keyof typeof map] || 'ng-badge-caution'
}

function formatDate(dateStr: string | null) {
  if (!dateStr) return '-'
  return new Date(dateStr).toLocaleString('it-IT')
}

export default function ImportJobsPage() {
  const [jobs, setJobs] = useState<DataImportJob[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    void fetchJobs()
  }, [])

  async function fetchJobs() {
    try {
      setLoading(true)
      const data = await listImportJobs(100, 0)
      setJobs(data)
    } catch (err) {
      console.error('Failed to fetch import jobs:', err)
      setError('Impossibile caricare i job di import')
    } finally {
      setLoading(false)
    }
  }

  if (loading) {
    return (
      <div className="ng-page" style={{ maxWidth: 1200, padding: '28px 32px' }}>
        <div className="ng-card" style={{ padding: 24, textAlign: 'center', color: 'var(--ng-gray-400)' }}>
          Caricamento job di import...
        </div>
      </div>
    )
  }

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
          <h1 className="page-title">Stato Import</h1>
          <p style={{ marginTop: 6, fontSize: 13, color: 'var(--ng-gray-400)' }}>Monitora tutti i job di importazione dati.</p>
        </div>
        <Link href="/data-hub" className="ng-btn" style={{ textDecoration: 'none' }}>
          ← Data Hub
        </Link>
      </header>

      {error ? (
        <div className="ng-card" style={{ padding: 14, marginBottom: 18, borderColor: '#F7C1C1', background: '#FCEBEB', color: '#791F1F' }}>
          {error}
        </div>
      ) : null}

      <section className="ng-card" style={{ overflow: 'hidden' }}>
        <table className="ng-table">
          <thead>
            <tr>
              {['Data creazione', 'Tipo', 'Stato', 'Righe', 'Note'].map((head) => (
                <th key={head}>{head}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {jobs.length === 0 ? (
              <tr>
                <td colSpan={5} style={{ textAlign: 'center', padding: 28, color: 'var(--ng-gray-400)' }}>
                  Nessun job di import trovato
                </td>
              </tr>
            ) : (
              jobs.map((job) => (
                <tr key={job.id}>
                  <td className="ng-mono">{formatDate(job.created_at)}</td>
                  <td>{job.job_type}</td>
                  <td>
                    <span className={getStatusBadge(job.status)}>{job.status}</span>
                  </td>
                  <td className="ng-mono">
                    {job.rows_processed !== null ? `${job.rows_success || 0} / ${job.rows_failed || 0} / ${job.rows_processed}` : '-'}
                  </td>
                  <td>
                    {job.error_message ? (
                      <span style={{ color: '#A32D2D', fontSize: 12 }}>{job.error_message}</span>
                    ) : (
                      <span style={{ color: '#888780', fontSize: 12 }}>{job.metadata_json?.filename || '-'}</span>
                    )}
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </section>
    </div>
  )
}
