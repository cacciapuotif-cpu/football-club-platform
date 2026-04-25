'use client'

import Link from 'next/link'
import { usePathname } from 'next/navigation'
import {
  Activity,
  Bell,
  Brain,
  ClipboardList,
  Database,
  FileBarChart2,
  Heart,
  LayoutDashboard,
  type LucideIcon,
  RefreshCw,
  ShieldHalf,
  Users,
  Video,
} from 'lucide-react'

type NavItem = {
  name: string
  path: string
  icon: LucideIcon
  badge?: string
}

type NavGroup = {
  label: string
  items: NavItem[]
}

const NAV_GROUPS: NavGroup[] = [
  {
    label: '',
    items: [{ name: 'Dashboard', path: '/', icon: LayoutDashboard }],
  },
  {
    label: 'ROSTER',
    items: [
      { name: 'Giocatori', path: '/players', icon: Users },
      { name: 'Squadre', path: '/teams', icon: ShieldHalf },
    ],
  },
  {
    label: 'ALLENAMENTO',
    items: [
      { name: 'Sessioni', path: '/sessions', icon: Activity },
      { name: 'Video Analysis', path: '/video-analysis', icon: Video },
    ],
  },
  {
    label: 'SALUTE',
    items: [
      { name: 'Wellness', path: '/wellness', icon: Heart },
      { name: 'Questionari', path: '/questionnaires', icon: ClipboardList },
      { name: 'Alerts', path: '/alerts', icon: Bell, badge: '4' },
    ],
  },
  {
    label: 'ANALYTICS',
    items: [
      { name: 'ML Predittivo', path: '/ml-predictive', icon: Brain },
      { name: 'Report', path: '/report', icon: FileBarChart2 },
      { name: 'Data Hub', path: '/data-hub', icon: Database },
      { name: 'Sync', path: '/sync-monitoring', icon: RefreshCw },
    ],
  },
]

export default function Navbar() {
  const pathname = usePathname()

  const isActive = (path: string) => {
    if (path === '/') {
      return pathname === '/'
    }
    return pathname === path || pathname.startsWith(`${path}/`)
  }

  return (
    <aside className="sidebar-wrapper">
      <nav className="sidebar" aria-label="Primary">
        <div className="sidebar-logo">
          <div className="sidebar-logo-mark">NG</div>
          <div className="sidebar-logo-text">
            <div className="sidebar-logo-name">NEXTGOAL</div>
            <div className="sidebar-logo-sub">FOOTBALL CLUB PLATFORM</div>
          </div>
        </div>

        <div className="sidebar-nav">
          {NAV_GROUPS.map((group) => (
            <div key={group.label || 'dashboard'} className="sidebar-section">
              {group.label ? <div className="sidebar-section-label">{group.label}</div> : null}
              {group.items.map((item) => (
                <Link
                  key={item.path}
                  href={item.path}
                  className={`sidebar-item ${isActive(item.path) ? 'active' : ''}`}
                  prefetch={false}
                  aria-current={isActive(item.path) ? 'page' : undefined}
                >
                  <span className="sidebar-item-icon">
                    <item.icon size={16} strokeWidth={1.9} />
                  </span>
                  <span className="sidebar-item-label">{item.name}</span>
                  {item.badge ? <span className="sidebar-item-badge">{item.badge}</span> : null}
                </Link>
              ))}
            </div>
          ))}
        </div>

        <div className="sidebar-footer">
          <div className="sidebar-user">
            <div className="sidebar-user-avatar">NG</div>
            <div>
              <div className="sidebar-user-name">NextGoal Club</div>
              <div className="sidebar-user-plan">Pro · 3 squadre</div>
            </div>
          </div>
        </div>
      </nav>
    </aside>
  )
}
