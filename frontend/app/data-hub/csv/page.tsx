'use client'

import { useState } from 'react'
import { useRouter } from 'next/navigation'
import Link from 'next/link'
import { uploadCSV } from '@/lib/api/data-ingestion'
import type { ImportJobType } from '@/types/import-jobs'

export default function CSVUploadPage() {
  const router = useRouter()
  const [importType, setImportType] = useState<ImportJobType>('csv_players')
  const [file, setFile] = useState<File | null>(null)
  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [success, setSuccess] = useState(false)

  const importTypes: { value: ImportJobType; label: string }[] = [
    { value: 'csv_players', label: 'Giocatori' },
    { value: 'csv_sessions', label: 'Sessioni Allenamento' },
    { value: 'csv_wellness', label: 'Dati Wellness' },
    { value: 'csv_training_metrics', label: 'Metriche Allenamento' },
    { value: 'csv_match_metrics', label: 'Metriche Partita' },
  ]

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()

    if (!file) {
      setError('Seleziona un file CSV')
      return
    }

    try {
      setUploading(true)
      setError(null)

      const job = await uploadCSV(file, importType)

      setSuccess(true)
      setTimeout(() => {
        router.push('/data-hub/jobs')
      }, 2000)
    } catch (err: any) {
      console.error('Failed to upload CSV:', err)
      setError(err.response?.data?.detail || 'Errore durante il caricamento del file')
    } finally {
      setUploading(false)
    }
  }

  return (
    <div className="container mx-auto px-4 py-8 max-w-2xl">
      <div className="flex justify-between items-center mb-8">
        <div>
          <h1 className="text-3xl font-bold text-gray-900 mb-2">Import CSV</h1>
          <p className="text-gray-600">Carica un file CSV per importare dati</p>
        </div>
        <Link
          href="/data-hub"
          className="px-4 py-2 bg-gray-100 text-gray-700 rounded-lg hover:bg-gray-200 transition-colors"
        >
          ← Data Hub
        </Link>
      </div>

      <div className="bg-white rounded-lg shadow-lg p-8">
        <form onSubmit={handleSubmit} className="space-y-6">
          {/* Select Import Type */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Tipo di Import
            </label>
            <select
              value={importType}
              onChange={(e) => setImportType(e.target.value as ImportJobType)}
              className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
            >
              {importTypes.map((type) => (
                <option key={type.value} value={type.value}>
                  {type.label}
                </option>
              ))}
            </select>
          </div>

          {/* File Upload */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              File CSV
            </label>
            <div className="mt-1 flex justify-center px-6 pt-5 pb-6 border-2 border-gray-300 border-dashed rounded-lg hover:border-gray-400 transition-colors">
              <div className="space-y-1 text-center">
                <svg
                  className="mx-auto h-12 w-12 text-gray-400"
                  stroke="currentColor"
                  fill="none"
                  viewBox="0 0 48 48"
                >
                  <path
                    d="M28 8H12a4 4 0 00-4 4v20m32-12v8m0 0v8a4 4 0 01-4 4H12a4 4 0 01-4-4v-4m32-4l-3.172-3.172a4 4 0 00-5.656 0L28 28M8 32l9.172-9.172a4 4 0 015.656 0L28 28m0 0l4 4m4-24h8m-4-4v8m-12 4h.02"
                    strokeWidth={2}
                    strokeLinecap="round"
                    strokeLinejoin="round"
                  />
                </svg>
                <div className="flex text-sm text-gray-600">
                  <label className="relative cursor-pointer bg-white rounded-md font-medium text-blue-600 hover:text-blue-500 focus-within:outline-none">
                    <span>Carica un file</span>
                    <input
                      type="file"
                      className="sr-only"
                      accept=".csv"
                      onChange={(e) => setFile(e.target.files?.[0] || null)}
                    />
                  </label>
                  <p className="pl-1">o trascina qui</p>
                </div>
                <p className="text-xs text-gray-500">Solo file CSV</p>
              </div>
            </div>
            {file && (
              <p className="mt-2 text-sm text-gray-600">
                File selezionato: <span className="font-medium">{file.name}</span>
              </p>
            )}
          </div>

          {/* Error Message */}
          {error && (
            <div className="bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded">
              {error}
            </div>
          )}

          {/* Success Message */}
          {success && (
            <div className="bg-green-100 border border-green-400 text-green-700 px-4 py-3 rounded">
              File caricato con successo! Reindirizzamento...
            </div>
          )}

          {/* Submit Button */}
          <div className="flex gap-4">
            <button
              type="submit"
              disabled={uploading || !file}
              className="flex-1 px-6 py-3 rounded-lg transition-colors font-medium disabled:opacity-50 disabled:cursor-not-allowed"
              style={{ background: '#185FA5', color: '#fff' }}
            >
              {uploading ? 'Caricamento...' : 'Carica CSV'}
            </button>
            <Link
              href="/data-hub/jobs"
              className="px-6 py-3 bg-gray-100 text-gray-700 rounded-lg hover:bg-gray-200 transition-colors font-medium text-center"
            >
              Vedi Job
            </Link>
          </div>
        </form>
      </div>
    </div>
  )
}
