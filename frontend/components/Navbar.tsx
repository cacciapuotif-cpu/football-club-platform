'use client'

import Link from 'next/link'
import { useEffect, useState } from 'react'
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
  Lightbulb,
  LogOut,
  type LucideIcon,
  Menu,
  RefreshCw,
  ShieldHalf,
  Users,
  Video,
  X,
} from 'lucide-react'
import { useAuth, useIsPublicRoute } from '@/lib/auth/AuthProvider'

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
      { name: 'Consigli', path: '/monitoring', icon: Lightbulb },
      { name: 'ML Predittivo', path: '/ml-predictive', icon: Brain },
      { name: 'Report', path: '/report', icon: FileBarChart2 },
      { name: 'Data Hub', path: '/data-hub', icon: Database },
      { name: 'Sync', path: '/sync-monitoring', icon: RefreshCw },
    ],
  },
]

function SidebarContent({
  isActive,
  isMobile,
  onClose,
  onLogout,
}: {
  isActive: (path: string) => boolean
  isMobile: boolean
  onClose: () => void
  onLogout: () => void
}) {
  return (
    <nav className="sidebar" style={{ width: isMobile ? 280 : 220 }} aria-label="Primary">
      <div className="sidebar-logo">
        <div className="sidebar-logo-mark">NG</div>
        <div className="sidebar-logo-text">
          <div className="sidebar-logo-name">NEXTGOAL</div>
          <div className="sidebar-logo-sub">FOOTBALL CLUB PLATFORM</div>
        </div>
        {isMobile && (
          <button onClick={onClose} className="ng-drawer-close" aria-label="Chiudi menu">
            <X size={18} />
          </button>
        )}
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
            <div className="sidebar-user-plan">Sessione staff</div>
          </div>
        </div>
        <button type="button" className="sidebar-logout" onClick={onLogout}>
          <LogOut size={15} aria-hidden="true" />
          Logout
        </button>
      </div>
    </nav>
  )
}

export default function Navbar() {
  const pathname = usePathname()
  const { logout } = useAuth()
  const isPublicRoute = useIsPublicRoute()
  const [isOpen, setIsOpen] = useState(false)
  const [isMobile, setIsMobile] = useState(false)

  useEffect(() => {
    const check = () => setIsMobile(window.innerWidth < 1024)
    check()
    window.addEventListener('resize', check)
    return () => window.removeEventListener('resize', check)
  }, [])

  // Close drawer on navigation
  useEffect(() => {
    setIsOpen(false)
  }, [pathname])

  // Lock body scroll when drawer open
  useEffect(() => {
    if (isOpen) document.body.style.overflow = 'hidden'
    else document.body.style.overflow = ''
    return () => {
      document.body.style.overflow = ''
    }
  }, [isOpen])

  const isActive = (path: string) => {
    if (path === '/') return pathname === '/'
    return pathname === path || pathname.startsWith(`${path}/`)
  }

  if (isPublicRoute) {
    return null
  }

  if (isMobile) {
    return (
      <>
        <button
          onClick={() => setIsOpen(true)}
          className="ng-hamburger"
          aria-label="Apri menu"
          aria-expanded={isOpen}
        >
          <Menu size={20} color="#EAF3DE" />
        </button>

        {isOpen && (
          <div
            className="ng-drawer-backdrop"
            onClick={() => setIsOpen(false)}
            aria-hidden="true"
          />
        )}

        <div className={`ng-drawer${isOpen ? ' ng-drawer-open' : ''}`}>
          <SidebarContent isActive={isActive} isMobile={true} onClose={() => setIsOpen(false)} onLogout={logout} />
        </div>
      </>
    )
  }

  // Desktop: static sidebar
  return (
    <aside className="sidebar-wrapper">
      <SidebarContent isActive={isActive} isMobile={false} onClose={() => {}} onLogout={logout} />
    </aside>
  )
}
