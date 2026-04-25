'use client'

import { useState } from 'react'
import type { WellnessSummary } from '@/types/wellness'

interface WellnessTableProps {
  data: WellnessSummary[]
  loading: boolean
  onRowClick: (playerId: string) => void
  onSort: (sort: string) => void
  currentSort: string
}

export default function WellnessTable({
  data,
  loading,
  onRowClick,
  onSort,
  currentSort,
}: WellnessTableProps) {
  const getSortIcon = (column: string) => {
    if (currentSort === `${column}_asc`) return '↑'
    if (currentSort === `${column}_desc`) return '↓'
    return '↕'
  }

  const toggleSort = (column: string) => {
    const currentDirection = currentSort.includes('_asc') ? 'asc' : 'desc'
    const newDirection = currentDirection === 'asc' ? 'desc' : 'asc'

    if (currentSort.startsWith(column)) {
      onSort(`${column}_${newDirection}`)
    } else {
      onSort(`${column}_asc`)
    }
  }

  if (loading) {
    return (
      <div className="overflow-hidden rounded-xl border border-[#D3D1C7] bg-white shadow-sm">
        <div className="animate-pulse">
          <div className="h-12 bg-gray-200"></div>
          {[...Array(5)].map((_, i) => (
            <div key={i} className="h-16 bg-gray-100 border-t border-gray-200"></div>
          ))}
        </div>
      </div>
    )
  }

  if (data.length === 0) {
    return (
      <div className="rounded-xl border border-[#D3D1C7] bg-white p-8 text-center shadow-sm">
        <div className="text-lg text-[#888780]">
          <svg
            className="mx-auto h-12 w-12 mb-4"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
            />
          </svg>
          <p>Nessuna sessione wellness trovata nel periodo selezionato</p>
        </div>
      </div>
    )
  }

  return (
    <div className="overflow-hidden rounded-xl border border-[#D3D1C7] bg-white shadow-sm">
      <table className="min-w-full divide-y divide-[#D3D1C7]">
        <thead className="bg-[#F8F7F4]">
          <tr>
            <th
              scope="col"
              className="cursor-pointer px-6 py-3 text-left text-xs font-semibold uppercase tracking-[0.07em] text-[#888780] hover:bg-[#F1EFE8]"
              onClick={() => toggleSort('last_name')}
            >
              <div className="flex items-center space-x-1">
                <span>Last Name</span>
                <span className="text-[#888780]">{getSortIcon('last_name')}</span>
              </div>
            </th>
            <th
              scope="col"
              className="px-6 py-3 text-left text-xs font-semibold uppercase tracking-[0.07em] text-[#888780]"
            >
              First Name
            </th>
            <th
              scope="col"
              className="px-6 py-3 text-left text-xs font-semibold uppercase tracking-[0.07em] text-[#888780]"
            >
              Role
            </th>
            <th
              scope="col"
              className="cursor-pointer px-6 py-3 text-left text-xs font-semibold uppercase tracking-[0.07em] text-[#888780] hover:bg-[#F1EFE8]"
              onClick={() => toggleSort('sessions')}
            >
              <div className="flex items-center space-x-1">
                <span># Sessioni</span>
                <span className="text-[#888780]">{getSortIcon('sessions')}</span>
              </div>
            </th>
            <th
              scope="col"
              className="cursor-pointer px-6 py-3 text-left text-xs font-semibold uppercase tracking-[0.07em] text-[#888780] hover:bg-[#F1EFE8]"
              onClick={() => toggleSort('last_entry')}
            >
              <div className="flex items-center space-x-1">
                <span>Ultima Entry</span>
                <span className="text-[#888780]">{getSortIcon('last_entry')}</span>
              </div>
            </th>
          </tr>
        </thead>
        <tbody className="divide-y divide-[#F1EFE8] bg-white">
          {data.map((player) => (
            <tr
              key={player.player_id}
              onClick={() => onRowClick(player.player_id)}
              className="cursor-pointer transition-colors hover:bg-[#F8F7F4]"
              tabIndex={0}
              role="button"
              onKeyDown={(e) => {
                if (e.key === 'Enter' || e.key === ' ') {
                  e.preventDefault()
                  onRowClick(player.player_id)
                }
              }}
            >
              <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-[#1A1917]">
                {player.last_name}
              </td>
              <td className="px-6 py-4 whitespace-nowrap text-sm text-[#5F5E5A]">
                {player.first_name}
              </td>
              <td className="px-6 py-4 whitespace-nowrap text-sm text-[#5F5E5A]">
                <span
                  className={`inline-flex rounded-full px-2 py-1 text-xs font-semibold ${getRoleBadgeColor(
                    player.role
                  )}`}
                >
                  {player.role}
                </span>
              </td>
              <td className="px-6 py-4 whitespace-nowrap text-sm text-[#1A1917]">
                <span className="font-mono font-semibold">{player.wellness_sessions_count}</span>
              </td>
              <td className="px-6 py-4 whitespace-nowrap text-sm text-[#5F5E5A]">
                {player.last_entry_date
                  ? formatDate(player.last_entry_date)
                  : <span className="italic text-[#888780]">Mai</span>}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function getRoleBadgeColor(role: string): string {
  switch (role) {
    case 'GK':
      return 'bg-[#FAEEDA] text-[#633806]'
    case 'DF':
      return 'bg-[#E6F1FB] text-[#0C447C]'
    case 'MF':
      return 'bg-[#EAF3DE] text-[#27500A]'
    case 'FW':
      return 'bg-[#FCEBEB] text-[#791F1F]'
    default:
      return 'bg-[#F1EFE8] text-[#5F5E5A]'
  }
}

function formatDate(dateString: string): string {
  const date = new Date(dateString)
  return new Intl.DateTimeFormat('it-IT', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
  }).format(date)
}
