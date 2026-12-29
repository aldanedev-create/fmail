import { router } from '@inertiajs/react'
import type { FormEvent, ReactNode } from 'react'
import type { Counts, Label } from '@/types/domain'
import { Sidebar } from './Sidebar'

interface LayoutProps {
  me: string
  folder: string
  counts: Counts
  labels?: Label[]
  search?: string
  flash?: { success?: string; error?: string }
  activeLabelId?: number | null
  children: ReactNode
}

export function Layout({ me, folder, counts, labels = [], search = '', flash, activeLabelId = null, children }: LayoutProps) {
  const onSearch = (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault()
    const input = e.currentTarget.elements.namedItem('q') as HTMLInputElement | null
    const q = input?.value ?? ''
    router.visit(`/?folder=${folder}${q ? `&q=${encodeURIComponent(q)}` : ''}`)
  }

  return (
    <div className="container-fluid py-3">
      <nav className="navbar navbar-light bg-light rounded mb-3 px-3">
        <span className="navbar-brand mb-0 h5">fmail</span>
        <form className="d-flex" onSubmit={onSearch}>
          <input className="form-control me-2" name="q" aria-label="Search" defaultValue={search} placeholder="Search" />
          <button className="btn btn-outline-secondary" type="submit">Search</button>
        </form>
        <span className="ms-3 d-flex align-items-center">
          <span className="me-3 text-muted">{me}</span>
          <button className="btn btn-outline-secondary btn-sm" onClick={() => router.post('/logout')}>Sign out</button>
        </span>
      </nav>
      {flash?.success && <div role="status" data-testid="flash" className="alert alert-success">{flash.success}</div>}
      {flash?.error && <div role="alert" className="alert alert-danger">{flash.error}</div>}
      <div className="row g-3">
        <div className="col-md-2">
          <Sidebar folder={folder} counts={counts} labels={labels} activeLabelId={activeLabelId} />
        </div>
        <div className="col-md-10">{children}</div>
      </div>
    </div>
  )
}
