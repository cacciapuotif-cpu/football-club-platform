'use client'

import { useEffect, useState } from 'react'
import Link from 'next/link'
import { listQuestionnaires, createQuestionnaireLink } from '@/lib/api/questionnaires'
import { fetchTeams } from '@/lib/api/teams'
import QuestionnairesGuideModal from '@/components/questionnaires/QuestionnairesGuideModal'
import type { Questionnaire } from '@/types/questionnaires'

interface Team {
  id: string
  name: string
}

export default function QuestionnairesPage() {
  const [questionnaires, setQuestionnaires] = useState<Questionnaire[]>([])
  const [teams, setTeams] = useState<Team[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [generatingLink, setGeneratingLink] = useState<string | null>(null)
  const [showTeamModal, setShowTeamModal] = useState(false)
  const [selectedQuestionnaire, setSelectedQuestionnaire] = useState<string | null>(null)
  const [showGuide, setShowGuide] = useState(false)

  useEffect(() => {
    fetchQuestionnaires()
    loadTeams()
  }, [])

  async function fetchQuestionnaires() {
    try {
      setLoading(true)
      const data = await listQuestionnaires()
      setQuestionnaires(data)
    } catch (err) {
      console.error('Failed to fetch questionnaires:', err)
      setError('Failed to load questionnaires')
    } finally {
      setLoading(false)
    }
  }

  async function loadTeams() {
    try {
      const data = await fetchTeams()
      setTeams(data)
    } catch (err) {
      console.error('Failed to fetch teams:', err)
    }
  }

  function handleGenerateLinkClick(questionnaireId: string) {
    setSelectedQuestionnaire(questionnaireId)
    setShowTeamModal(true)
  }

  async function handleGenerateLink(teamId: string) {
    if (!selectedQuestionnaire) return

    try {
      setGeneratingLink(selectedQuestionnaire)
      setShowTeamModal(false)

      // Generate link with 30 days expiration
      const expiresAt = new Date()
      expiresAt.setDate(expiresAt.getDate() + 30)

      const link = await createQuestionnaireLink({
        questionnaire_id: selectedQuestionnaire,
        team_id: teamId,
        expires_at: expiresAt.toISOString(),
      })

      // Copy link to clipboard
      const publicUrl = `${window.location.origin}/q/${link.token}`
      await navigator.clipboard.writeText(publicUrl)

      alert(`Public link copied to clipboard:\n${publicUrl}\n\nShare this link with your athletes via WhatsApp, email, or any messaging app.`)
    } catch (err) {
      console.error('Failed to generate link:', err)
      alert('Error generating link')
    } finally {
      setGeneratingLink(null)
      setSelectedQuestionnaire(null)
    }
  }

  if (loading) {
    return (
      <div className="container mx-auto px-4 py-8">
        <div className="animate-pulse">
          <div className="h-8 bg-gray-200 rounded w-1/4 mb-8"></div>
          <div className="h-64 bg-gray-200 rounded"></div>
        </div>
      </div>
    )
  }

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="flex flex-col lg:flex-row justify-between items-start lg:items-center mb-8 gap-4">
        <div>
          <h1 className="text-3xl font-bold text-gray-900 mb-2">Questionari</h1>
          <p className="text-gray-600">
            Gestisci questionari psicologici, wellness e lifestyle per i tuoi atleti
          </p>
        </div>
        <div className="flex flex-wrap gap-3">
          <button
            type="button"
            onClick={() => setShowGuide(true)}
            className="rounded-xl border border-blue-200 bg-blue-50 px-4 py-2 text-sm font-semibold text-blue-700 hover:bg-blue-100 focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            Apri guida rapida
          </button>
          <Link
            href="/questionnaires/new"
            className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors font-medium"
          >
            + Nuovo Questionario
          </Link>
          <Link
            href="/data-hub"
            className="px-4 py-2 bg-gray-100 text-gray-700 rounded-lg hover:bg-gray-200 transition-colors"
          >
            ← Data Hub
          </Link>
        </div>
      </div>

      {error && (
        <div className="bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded mb-4">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {questionnaires.length === 0 ? (
          <div className="col-span-full text-center py-12 text-gray-400">
            <p>Nessun questionario trovato</p>
            <p className="text-sm mt-2">
              Crea il tuo primo questionario per iniziare a raccogliere dati dai tuoi atleti
            </p>
          </div>
        ) : (
          questionnaires.map((q) => (
            <div key={q.id} className="bg-white rounded-lg shadow p-6 border border-gray-200">
              <div className="flex items-center justify-between mb-4">
                <span
                  className={`px-2 py-1 text-xs font-semibold rounded-full ${
                    q.is_active ? 'bg-green-100 text-green-800' : 'bg-gray-100 text-gray-800'
                  }`}
                >
                  {q.is_active ? 'Attivo' : 'Inattivo'}
                </span>
                <span className="text-xs text-gray-500">{q.area}</span>
              </div>

              <h3 className="text-lg font-semibold text-gray-900 mb-2">{q.name}</h3>

              {q.description && (
                <p className="text-sm text-gray-600 mb-4">{q.description}</p>
              )}

              <div className="text-xs text-gray-500 mb-4">
                {q.items.length} domande
              </div>

              <div className="space-y-2">
                <Link
                  href={`/questionnaires/${q.id}`}
                  className="block w-full bg-gray-100 text-gray-700 px-4 py-2 rounded-lg hover:bg-gray-200 transition-colors text-sm font-medium text-center"
                >
                  Visualizza Dettagli
                </Link>
                <button
                  onClick={() => handleGenerateLinkClick(q.id)}
                  disabled={generatingLink === q.id}
                  className="w-full bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700 transition-colors text-sm font-medium disabled:opacity-50"
                >
                  {generatingLink === q.id ? 'Generating...' : 'Generate Public Link'}
                </button>
              </div>
            </div>
          ))
        )}
      </div>

      <div className="mt-8 p-4 bg-blue-50 border border-blue-200 rounded-lg">
        <p className="text-sm text-blue-800">
          <strong>💡 Tip:</strong> Click "Generate Public Link" to create a shareable link
          that your athletes can fill out from their smartphones without logging in.
        </p>
      </div>

      {/* Team Selection Modal */}
      {showTeamModal && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-2xl shadow-2xl max-w-md w-full p-6">
            <h3 className="text-xl font-bold text-gray-900 mb-4">Select Team</h3>
            <p className="text-sm text-gray-600 mb-6">
              Choose which team will receive this questionnaire link.
            </p>

            {teams.length === 0 ? (
              <div className="text-center py-8 text-gray-400">
                <p>No teams found</p>
                <p className="text-xs mt-2">Create a team first to generate links</p>
              </div>
            ) : (
              <div className="space-y-2 mb-6">
                {teams.map((team) => (
                  <button
                    key={team.id}
                    onClick={() => handleGenerateLink(team.id)}
                    className="w-full text-left px-4 py-3 border-2 border-gray-300 rounded-xl hover:border-blue-500 hover:bg-blue-50 transition-all font-medium"
                  >
                    {team.name}
                  </button>
                ))}
              </div>
            )}

            <button
              onClick={() => {
                setShowTeamModal(false)
                setSelectedQuestionnaire(null)
              }}
              className="w-full px-4 py-2 bg-gray-100 text-gray-700 rounded-lg hover:bg-gray-200 transition-colors"
            >
              Cancel
            </button>
          </div>
        </div>
      )}

      <QuestionnairesGuideModal open={showGuide} onClose={() => setShowGuide(false)} />
    </div>
  )
}
