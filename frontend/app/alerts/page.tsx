'use client'

import AlertsDashboard from '@/components/alerts/AlertsDashboard'
import Link from 'next/link'

export default function AlertsPage() {
  return (
    <main className="ng-page max-w-5xl">
      <Link href="/#feed" className="text-sm font-medium text-[#185FA5]">← Insights</Link>
      <header className="my-5">
        <p className="section-label mb-1">Strumento operativo</p>
        <h1 className="page-title text-2xl">Registro alert</h1>
        <p className="mt-2 text-sm text-[#5F5E5A]">Le card della superficie Insights restano soggette al gate; qui si gestiscono gli alert operativi.</p>
      </header>
      <AlertsDashboard />
    </main>
  )
}
