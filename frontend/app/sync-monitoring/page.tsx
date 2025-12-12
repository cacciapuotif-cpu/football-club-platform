'use client'

import { useEffect, useState } from 'react'
import { useRouter } from 'next/navigation'

interface SyncMetrics {
  success_rate: number
  failure_rate: number
  total_operations: number
  daily_stats: DailyStat[]
  operation_counts: Record<string, number>
  avg_durations_ms: Record<string, number>
  recent_operations: RecentOperation[]
  timestamp: string
}

interface DailyStat {
  date: string
  operation_type: string
  status: string
  count: number
  avg_duration_ms: number | null
}

interface RecentOperation {
  id: string
  tenant_id: string | null
  operation_type: string
  status: string
  source_id: string | null
  target_id: string | null
  duration_ms: number | null
  error_message: string | null
  created_at: string
}

export default function SyncMonitoringPage() {
  const router = useRouter()
  const [metrics, setMetrics] = useState<SyncMetrics | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [autoRefresh, setAutoRefresh] = useState(true)

  const fetchMetrics = async () => {
    try {
      const token = localStorage.getItem('access_token')

      const headers: HeadersInit = {
        'Content-Type': 'application/json',
      }

      if (process.env.NEXT_PUBLIC_SKIP_AUTH !== 'true' && token) {
        headers['Authorization'] = `Bearer ${token}`
      }

      const response = await fetch('http://localhost:8000/api/v1/sync/metrics', {
        headers,
      })

      if (!response.ok) {
        throw new Error('Failed to fetch sync metrics')
      }

      const data = await response.json()
      setMetrics(data)
      setError(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unknown error')
      console.error('Error fetching sync metrics:', err)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    // Check authentication
    if (process.env.NEXT_PUBLIC_SKIP_AUTH !== 'true') {
      const token = localStorage.getItem('access_token')
      if (!token) {
        router.push('/login')
        return
      }
    }

    // Initial fetch
    fetchMetrics()

    // Auto-refresh every 5 seconds
    let interval: NodeJS.Timeout | null = null
    if (autoRefresh) {
      interval = setInterval(fetchMetrics, 5000)
    }

    return () => {
      if (interval) clearInterval(interval)
    }
  }, [router, autoRefresh])

  const formatPercentage = (value: number) => {
    return `${(value * 100).toFixed(2)}%`
  }

  const formatDate = (dateStr: string) => {
    const date = new Date(dateStr)
    return date.toLocaleDateString()
  }

  const formatDateTime = (dateStr: string) => {
    const date = new Date(dateStr)
    return date.toLocaleString()
  }

  const getStatusBadgeClass = (status: string) => {
    if (status === 'success') {
      return 'bg-green-100 text-green-800'
    } else if (status === 'failure') {
      return 'bg-red-100 text-red-800'
    }
    return 'bg-gray-100 text-gray-800'
  }

  const getOperationTypeLabel = (type: string) => {
    const labels: Record<string, string> = {
      'player_to_athlete': 'Player → Athlete',
      'wellness_to_readings': 'Wellness → Readings',
      'session_to_session': 'Session → Session',
      'bulk_migration': 'Bulk Migration',
    }
    return labels[type] || type
  }

  if (loading && !metrics) {
    return (
      <div className="min-h-screen bg-gray-50 p-8">
        <div className="max-w-7xl mx-auto">
          <div className="flex items-center justify-center h-64">
            <div className="text-gray-500">Loading sync monitoring data...</div>
          </div>
        </div>
      </div>
    )
  }

  if (error && !metrics) {
    return (
      <div className="min-h-screen bg-gray-50 p-8">
        <div className="max-w-7xl mx-auto">
          <div className="bg-red-50 border border-red-200 rounded-lg p-4">
            <h2 className="text-red-800 font-semibold mb-2">Error</h2>
            <p className="text-red-600">{error}</p>
            <button
              onClick={fetchMetrics}
              className="mt-4 px-4 py-2 bg-red-600 text-white rounded hover:bg-red-700"
            >
              Retry
            </button>
          </div>
        </div>
      </div>
    )
  }

  if (!metrics) {
    return null
  }

  // Aggregate daily stats by date
  const dailyAggregates: Record<string, { success: number; failure: number }> = {}
  metrics.daily_stats.forEach((stat) => {
    if (!dailyAggregates[stat.date]) {
      dailyAggregates[stat.date] = { success: 0, failure: 0 }
    }
    if (stat.status === 'success') {
      dailyAggregates[stat.date].success += stat.count
    } else if (stat.status === 'failure') {
      dailyAggregates[stat.date].failure += stat.count
    }
  })

  const dailyDates = Object.keys(dailyAggregates).sort()

  return (
    <div className="min-h-screen bg-gray-50 p-8">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900 mb-2">Sync Monitoring Dashboard</h1>
          <p className="text-gray-600">
            Real-time monitoring of sync operations between System A and System B
          </p>
          <div className="mt-4 flex items-center gap-4">
            <label className="flex items-center gap-2">
              <input
                type="checkbox"
                checked={autoRefresh}
                onChange={(e) => setAutoRefresh(e.target.checked)}
                className="rounded"
              />
              <span className="text-sm text-gray-700">Auto-refresh (5s)</span>
            </label>
            <button
              onClick={fetchMetrics}
              className="px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700 text-sm"
            >
              Refresh Now
            </button>
            <span className="text-sm text-gray-500">
              Last updated: {formatDateTime(metrics.timestamp)}
            </span>
          </div>
        </div>

        {/* Overview Cards */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
          <div className="bg-white rounded-lg shadow p-6">
            <h3 className="text-sm font-medium text-gray-500 mb-2">Success Rate</h3>
            <div className="text-3xl font-bold text-green-600">
              {formatPercentage(metrics.success_rate)}
            </div>
            <p className="text-sm text-gray-500 mt-1">
              {metrics.total_operations} total operations
            </p>
          </div>

          <div className="bg-white rounded-lg shadow p-6">
            <h3 className="text-sm font-medium text-gray-500 mb-2">Failure Rate</h3>
            <div className="text-3xl font-bold text-red-600">
              {formatPercentage(metrics.failure_rate)}
            </div>
            <p className="text-sm text-gray-500 mt-1">
              Monitor for anomalies
            </p>
          </div>

          <div className="bg-white rounded-lg shadow p-6">
            <h3 className="text-sm font-medium text-gray-500 mb-2">Total Operations</h3>
            <div className="text-3xl font-bold text-gray-900">
              {metrics.total_operations.toLocaleString()}
            </div>
            <p className="text-sm text-gray-500 mt-1">
              All time
            </p>
          </div>
        </div>

        {/* Daily Timeline Chart */}
        <div className="bg-white rounded-lg shadow p-6 mb-8">
          <h2 className="text-xl font-semibold text-gray-900 mb-4">Daily Operations Timeline</h2>
          <div className="overflow-x-auto">
            <div className="min-w-[600px]">
              <div className="flex items-end justify-between h-48 gap-2">
                {dailyDates.map((date) => {
                  const data = dailyAggregates[date]
                  const total = data.success + data.failure
                  const maxHeight = 160
                  const successHeight = total > 0 ? (data.success / total) * maxHeight : 0
                  const failureHeight = total > 0 ? (data.failure / total) * maxHeight : 0

                  return (
                    <div key={date} className="flex-1 flex flex-col items-center">
                      <div className="w-full flex flex-col justify-end items-center" style={{ height: `${maxHeight}px` }}>
                        <div
                          className="w-full bg-red-400 rounded-t"
                          style={{ height: `${failureHeight}px` }}
                          title={`Failures: ${data.failure}`}
                        />
                        <div
                          className="w-full bg-green-400"
                          style={{ height: `${successHeight}px` }}
                          title={`Success: ${data.success}`}
                        />
                      </div>
                      <div className="text-xs text-gray-500 mt-2 text-center">
                        {formatDate(date)}
                      </div>
                    </div>
                  )
                })}
              </div>
              <div className="flex gap-4 mt-4">
                <div className="flex items-center gap-2">
                  <div className="w-4 h-4 bg-green-400 rounded"></div>
                  <span className="text-sm text-gray-600">Success</span>
                </div>
                <div className="flex items-center gap-2">
                  <div className="w-4 h-4 bg-red-400 rounded"></div>
                  <span className="text-sm text-gray-600">Failure</span>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Operation Counts by Type */}
        <div className="bg-white rounded-lg shadow p-6 mb-8">
          <h2 className="text-xl font-semibold text-gray-900 mb-4">Operations by Type</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            {Object.entries(metrics.operation_counts).map(([key, count]) => {
              const [type, status] = key.split('_').reduce((acc, part, idx, arr) => {
                if (idx === arr.length - 1) {
                  return [acc[0], part]
                }
                return [acc[0] ? `${acc[0]}_${part}` : part, acc[1]]
              }, ['', ''] as [string, string])

              return (
                <div key={key} className="border rounded-lg p-4">
                  <div className="text-sm text-gray-600 mb-1">{getOperationTypeLabel(type)}</div>
                  <div className={`inline-flex px-2 py-1 text-xs rounded-full ${getStatusBadgeClass(status)} mb-2`}>
                    {status}
                  </div>
                  <div className="text-2xl font-bold text-gray-900">{count}</div>
                </div>
              )
            })}
          </div>
        </div>

        {/* Recent Operations Table */}
        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-xl font-semibold text-gray-900 mb-4">Recent Operations (Last 100)</h2>
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-gray-200">
              <thead>
                <tr>
                  <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Time
                  </th>
                  <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Operation
                  </th>
                  <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Status
                  </th>
                  <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Duration
                  </th>
                  <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Error
                  </th>
                </tr>
              </thead>
              <tbody className="bg-white divide-y divide-gray-200">
                {metrics.recent_operations.slice(0, 50).map((op) => (
                  <tr key={op.id} className="hover:bg-gray-50">
                    <td className="px-4 py-3 whitespace-nowrap text-sm text-gray-500">
                      {formatDateTime(op.created_at)}
                    </td>
                    <td className="px-4 py-3 whitespace-nowrap text-sm text-gray-900">
                      {getOperationTypeLabel(op.operation_type)}
                    </td>
                    <td className="px-4 py-3 whitespace-nowrap">
                      <span className={`inline-flex px-2 py-1 text-xs rounded-full ${getStatusBadgeClass(op.status)}`}>
                        {op.status}
                      </span>
                    </td>
                    <td className="px-4 py-3 whitespace-nowrap text-sm text-gray-500">
                      {op.duration_ms ? `${op.duration_ms.toFixed(2)}ms` : '-'}
                    </td>
                    <td className="px-4 py-3 text-sm text-red-600 max-w-xs truncate">
                      {op.error_message || '-'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  )
}
