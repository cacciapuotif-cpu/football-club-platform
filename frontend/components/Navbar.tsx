'use client'

import Link from 'next/link'
import { usePathname } from 'next/navigation'

type NavItem = {
  name: string
  path: string
}

const NAV_ITEMS: NavItem[] = [
  { name: 'Home', path: '/' },
  { name: 'Giocatori', path: '/players' },
  { name: 'Squadre', path: '/teams' },
  { name: 'Sessioni', path: '/sessions' },
  { name: 'Wellness', path: '/wellness' },
  { name: 'Report', path: '/report' },
  { name: 'ML Predittivo', path: '/ml-predictive' },
  { name: 'Video Analysis', path: '/video-analysis' },
  { name: 'Data Hub', path: '/data-hub' },
  { name: 'Questionari', path: '/questionnaires' },
]

export default function Navbar() {
  const pathname = usePathname()

  return (
    <nav className="bg-blue-600 text-white shadow-lg">
      <div className="container mx-auto px-4">
        <div className="flex items-center justify-between h-16">
          <Link href="/" className="text-xl font-bold" prefetch={false}>
            Football Club Platform ⚽
          </Link>

          <div className="flex space-x-4">
            {NAV_ITEMS.map((item) => (
              <Link
                key={item.path}
                href={item.path}
                className={`px-3 py-2 rounded-md text-sm font-medium transition-colors ${
                  pathname === item.path
                    ? 'bg-blue-700 text-white'
                    : 'text-blue-100 hover:bg-blue-500 hover:text-white'
                }`}
              >
                {item.name}
              </Link>
            ))}
          </div>
        </div>
      </div>
    </nav>
  )
}
