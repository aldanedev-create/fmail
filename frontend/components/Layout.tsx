import { router, Link } from '@inertiajs/react'
import { Mail, Menu, Search, LogOut } from 'lucide-react'
import { useState, type FormEvent, type ReactNode } from 'react'
import type { Counts, Label, TeamSummary } from '@/types/domain'
import { Sidebar } from './Sidebar'

interface LayoutProps {
  me: string
  folder: string
  counts: Counts
  labels?: Label[]
  search?: string
  flash?: { success?: string; error?: string }
  activeLabelId?: number | null
  teams?: TeamSummary[]
  activeTeamSlug?: string | null
  children: ReactNode
}

export function Layout({
  me, folder, counts, labels = [], search = '', flash, activeLabelId = null, teams = [], activeTeamSlug = null, children,
}: LayoutProps) {
  const [menuOpen, setMenuOpen] = useState(false)
  const onSearch = (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault()
    const input = e.currentTarget.elements.namedItem('q') as HTMLInputElement | null
    const q = input?.value ?? ''
    const scope = activeTeamSlug
      ? `team=${activeTeamSlug}`
      : activeLabelId !== null
        ? `label=${activeLabelId}`
        : `folder=${folder}`
    router.visit(`/?${scope}${q ? `&q=${encodeURIComponent(q)}` : ''}`)
  }

  return (
    <div className="gm-app">
      <header className="gm-header">
        <button
          type="button" className="gm-icon-btn gm-menu-btn" aria-label="Menu"
          aria-expanded={menuOpen} onClick={() => setMenuOpen(open => !open)}
        >
          <Menu size={20} />
        </button>
        <Link href="/" className="gm-logo">
          <Mail size={28} /> <span>fmail</span>
        </Link>
        <form className="gm-search" onSubmit={onSearch}>
          <Search size={20} />
          <input name="q" aria-label="Search" defaultValue={search} placeholder="Search mail" />
        </form>
        <div className="gm-header-actions">
          <span className="gm-user-email">{me}</span>
          <button
            type="button"
            className="gm-icon-btn"
            aria-label="Sign out"
            onClick={() => router.post('/logout')}
          >
            <LogOut size={20} />
          </button>
        </div>
      </header>

      {flash?.success && (
        <div role="status" data-testid="flash" className="gm-flash gm-flash--success">
          {flash.success}
        </div>
      )}
      {flash?.error && (
        <div role="alert" className="gm-flash gm-flash--error">{flash.error}</div>
      )}

      <div className="gm-body">
        <div
          className={`gm-sidebar ${menuOpen ? 'gm-sidebar--open' : ''}`}
          onClick={e => { if ((e.target as HTMLElement).closest('a')) setMenuOpen(false) }}
        >
          <Sidebar folder={folder} counts={counts} labels={labels} activeLabelId={activeLabelId} teams={teams} activeTeamSlug={activeTeamSlug} />
        </div>
        {menuOpen && <div className="gm-scrim" onClick={() => setMenuOpen(false)} />}
        <main className="gm-main">{children}</main>
      </div>
    </div>
  )
}
