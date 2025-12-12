'use client'

import { useState } from 'react'
import TeamPicker from '@/components/TeamPicker'
import VideoAnalysisGuideModal from '@/components/video-analysis/VideoAnalysisGuideModal'

// Import tab components (to be created)
import UploadProcessingTab from '@/components/video-analysis/UploadProcessingTab'
import TrackingTab from '@/components/video-analysis/TrackingTab'
import HeatmapTab from '@/components/video-analysis/HeatmapTab'
import EventsClipsTab from '@/components/video-analysis/EventsClipsTab'

type VideoAnalysisTab = 'upload' | 'tracking' | 'heatmap' | 'events'

export default function VideoAnalysisPage() {
  const [activeTab, setActiveTab] = useState<VideoAnalysisTab>('upload')
  const [showGuide, setShowGuide] = useState(false)

  const tabs: { id: VideoAnalysisTab; label: string; icon: string }[] = [
    { id: 'upload', label: 'Upload & Processing', icon: '📤' },
    { id: 'tracking', label: 'Tracking', icon: '📍' },
    { id: 'heatmap', label: 'Heatmap', icon: '🔥' },
    { id: 'events', label: 'Eventi & Clip', icon: '🎬' },
  ]

  return (
    <>
      <TeamPicker />
      <div className="container mx-auto px-4 py-8">
        <header className="mb-6">
          <div className="flex flex-col gap-3 lg:flex-row lg:items-start lg:justify-between">
            <div>
              <h1 className="text-3xl font-bold text-blue-600">Video Analysis</h1>
              <p className="mt-2 text-sm text-gray-600">
                Analisi video completa: caricamento, tracking giocatori, heatmap, eventi e generazione
                clip
              </p>
            </div>
            <button
              type="button"
              onClick={() => setShowGuide(true)}
              className="rounded-xl border border-blue-200 bg-blue-50 px-4 py-2 text-sm font-semibold text-blue-700 hover:bg-blue-100 focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              Apri guida rapida
            </button>
          </div>
        </header>

        {/* Tab Navigation */}
        <div className="mb-6 border-b border-gray-200">
          <nav className="-mb-px flex space-x-8" aria-label="Tabs">
            {tabs.map((tab) => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`whitespace-nowrap border-b-2 py-4 px-1 text-sm font-medium transition-colors ${
                  activeTab === tab.id
                    ? 'border-blue-500 text-blue-600'
                    : 'border-transparent text-gray-500 hover:border-gray-300 hover:text-gray-700'
                }`}
                aria-current={activeTab === tab.id ? 'page' : undefined}
              >
                <span className="mr-2">{tab.icon}</span>
                {tab.label}
              </button>
            ))}
          </nav>
        </div>

        {/* Tab Content */}
        <div className="mt-6">
          {activeTab === 'upload' && <UploadProcessingTab />}
          {activeTab === 'tracking' && <TrackingTab />}
          {activeTab === 'heatmap' && <HeatmapTab />}
          {activeTab === 'events' && <EventsClipsTab />}
        </div>
        <VideoAnalysisGuideModal open={showGuide} onClose={() => setShowGuide(false)} />
      </div>
    </>
  )
}

