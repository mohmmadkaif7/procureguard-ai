import type { Metadata } from 'next'
import { PROJECT_TITLE, TAGLINE } from '@/components/procurement'
import './globals.css'

export const metadata: Metadata = {
  title: `ProcureGuard AI | ${PROJECT_TITLE}`,
  description: TAGLINE,
}

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en-IN">
      <body>{children}</body>
    </html>
  )
}
