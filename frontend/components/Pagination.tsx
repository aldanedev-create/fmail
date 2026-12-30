import { Link } from '@inertiajs/react'

interface Props {
  folder: string
  search: string
  page: number
  total: number
  perPage: number
}

export function Pagination({ folder, search, page, total, perPage }: Props) {
  const pages = Math.max(1, Math.ceil(total / perPage))
  if (pages <= 1) return null
  const qs = (p: number) => {
    const params = new URLSearchParams()
    const current = new URLSearchParams(window.location.search)
    const team = current.get('team')
    const label = current.get('label')
    if (team) params.set('team', team)
    else if (label) params.set('label', label)
    else params.set('folder', folder)
    if (search) params.set('q', search)
    params.set('page', String(p))
    return `/?${params}`
  }
  return (
    <nav aria-label="Pagination" className="gm-pagination">
      {page > 1 && <Link href={qs(page - 1)}>Prev</Link>}
      <span className="gm-pagination-info" data-testid="page-info">{page} / {pages}</span>
      {page < pages && <Link href={qs(page + 1)}>Next</Link>}
    </nav>
  )
}
