'use client'

import { usePathname } from 'next/navigation'
import { useIsPublicRoute } from '@/lib/auth/AuthProvider'

const PAGE_TITLES: Record<string, string> = {
  '/': 'Insights',
  '/players': 'Giocatori',
  '/teams': 'Squadre',
  '/sessions': 'Sessioni',
  '/video-analysis': 'Video Analysis',
  '/wellness': 'Wellness',
  '/questionnaires': 'Questionari',
  '/alerts': 'Insights · Alert',
  '/monitoring': 'Insights · Consigli',
  '/ml-predictive': 'Insights · Readiness',
  '/report': 'Report',
  '/data-hub': 'Data Hub',
  '/sync-monitoring': 'Sync',
}

export function MobileTopbar() {
  const pathname = usePathname()
  const isPublicRoute = useIsPublicRoute()
  // Match exact or parent route
  const title =
    PAGE_TITLES[pathname] ??
    Object.entries(PAGE_TITLES).find(([key]) => key !== '/' && pathname.startsWith(key))?.[1] ??
    'NextGoal'

  if (isPublicRoute) return null

  return (
    <div className="ng-mobile-topbar">
      <span className="ng-mobile-topbar-title">{title}</span>
    </div>
  )
}
